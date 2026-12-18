"""单次用量核验与等任务、等验收标准的配对比较。"""

import argparse
import json
import math
import sys


def _object(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("JSON 键重复")
    return row


def _invalid_constant(value):
    raise ValueError("非法 JSON 常数")


def _rows(path):
    try:
        with open(path, encoding="utf-8-sig") as file:
            for number, line in enumerate(file, 1):
                try:
                    row = json.loads(line, object_pairs_hook=_object,
                                     parse_constant=_invalid_constant)
                except (ValueError, RecursionError):
                    raise ValueError(f"第 {number} 行 JSON 无效或键重复") from None
                if not isinstance(row, dict):
                    raise ValueError(f"第 {number} 行须为对象")
                yield row
    except (OSError, UnicodeError):
        raise ValueError("文件不可读或编码不是 UTF-8") from None


def _count(value):
    return type(value) is int and value >= 0


def _unknown(reason):
    return dict(status="unknown", reason=reason, input=None, output=None,
                cached=None, total=None, uncached_plus_output=None)


def _usage(inputs, outputs, cached):
    if not _count(inputs) or not _count(outputs):
        return _unknown("输入和输出用量必须是非负整数")
    if cached is not None and (not _count(cached) or cached > inputs):
        return _unknown("缓存用量无效或超出输入")
    total = inputs + outputs
    try:
        str(total)
    except ValueError:
        return _unknown("总用量超出 JSON 整数输出范围")
    return dict(status="ok", reason="缓存未报告" if cached is None else None,
                input=inputs, output=outputs, cached=cached, total=total,
                uncached_plus_output=None if cached is None else total - cached)


def normalize_deepseek(usage_dict):
    """只转换响应中的 usage 对象，不发起请求。"""
    if not isinstance(usage_dict, dict):
        return _unknown("缺少用量对象")
    hit = usage_dict.get("prompt_cache_hit_tokens")
    miss = usage_dict.get("prompt_cache_miss_tokens")
    result = _usage(usage_dict.get("prompt_tokens"), usage_dict.get("completion_tokens"), hit)
    if result["status"] != "ok":
        return result
    if "total_tokens" in usage_dict:
        total = usage_dict["total_tokens"]
        if not _count(total) or total != result["total"]:
            return _unknown("总用量与输入输出之和不符")
    if miss is not None and (not _count(miss) or miss > result["input"]
                             or (hit is not None and hit + miss != result["input"])):
        return _unknown("缓存未命中量与输入不符")
    return result


def _label(value):
    return isinstance(value, str) and bool(value.strip())


def examine(path):
    """核验单进程单轮事件。读完文件后才能确认完成事件唯一。"""
    ids = {}
    started = False
    items = False
    reconnects = 0
    result = None
    try:
        for number, event in enumerate(_rows(path), 1):
            if result is not None:
                return _unknown("完成后还有事件，可能重复或混流")
            for field in ("thread_id", "turn_id", "run_id", "session_id", "pid", "process_id"):
                if field in event:
                    value = event[field]
                    numeric_id = field in ("pid", "process_id") and _count(value)
                    if not (numeric_id or _label(value)) or ids.setdefault(field, value) != value:
                        return _unknown(f"第 {number} 行 {field} 无效或混流")
            kind = event.get("type")
            # Startup metadata warnings and recovered transport retries precede
            # valid completions on the Windows runner. Never count them as turns.
            if (not started and not items and kind == "item.completed"
                    and isinstance(event.get("item"), dict)
                    and event["item"].get("type") == "error"
                    and str(event["item"].get("message", "")).startswith("Model metadata for ")):
                continue
            if (started and kind == "error" and not event.get("error")
                    and str(event.get("message", "")).startswith("Reconnecting...")):
                reconnects += 1
                continue
            if (kind in ("error", "turn.failed") or event.get("error")
                    or event.get("status") in ("failed", "cancelled", "canceled", "incomplete", "error")):
                return _unknown(f"第 {number} 行报告失败")
            if kind == "thread.started":
                if number != 1 or "thread_id" not in ids:
                    return _unknown("线程开始事件重复、残缺或乱序")
            elif kind == "turn.started":
                if started or items:
                    return _unknown("轮次开始事件重复或乱序")
                started = True
            elif kind in ("item.started", "item.updated", "item.completed"):
                items = True
            elif kind == "turn.completed":
                usage = event.get("usage")
                if not isinstance(usage, dict):
                    return _unknown("完成事件缺少用量对象")
                result = _usage(usage.get("input_tokens"), usage.get("output_tokens"),
                                usage.get("cached_input_tokens"))
                if reconnects:
                    result["reconnects"] = reconnects
            else:
                return _unknown(f"第 {number} 行事件未知，无法排除混流")
    except ValueError as exc:
        return _unknown(str(exc))
    return result or _unknown("无完成事件")


GROUPS = ("baseline", "candidate")
METRICS = ("wall_seconds_per_delivery", "tokens_per_delivery", "first_pass_rate", "final_error_rate")


def _pairs(path):
    cases = {}
    for number, row in enumerate(_rows(path), 1):
        group = row.get("group")
        if group not in GROUPS or not all(_label(row.get(k)) for k in ("case", "task", "acceptance")):
            raise ValueError(f"第 {number} 行组别或配对标识无效")
        pair = cases.setdefault(row["case"], {})
        if group in pair:
            raise ValueError(f"第 {number} 行同一任务同组重复")
        pair[group] = row
        if any(type(row.get(k)) is not bool for k in ("first_pass", "final_error")):
            raise ValueError(f"第 {number} 行验收结果须为布尔值")
        wall, tokens = row.get("wall_seconds"), row.get("total_tokens")
        if wall is not None and (type(wall) not in (int, float) or not math.isfinite(wall) or wall < 0):
            raise ValueError(f"第 {number} 行耗时无效")
        if tokens is not None and not _count(tokens):
            raise ValueError(f"第 {number} 行用量无效")
    if not cases:
        raise ValueError("没有配对记录")
    for pair in cases.values():
        if len(pair) != 2:
            raise ValueError("有任务缺少配对记录")
        if any(pair["baseline"][k] != pair["candidate"][k] for k in ("task", "acceptance")):
            raise ValueError("两组任务或验收标准不一致")
    return cases


def _divide(a, b):
    if a is None or not b:
        return None
    value = a / b
    if not math.isfinite(value) or (a and value == 0):
        raise OverflowError
    return value


def _summary(rows):
    def total(key):
        values = [row.get(key) for row in rows]
        return None if None in values else sum(values)

    errors = total("final_error")
    qualified = len(rows) - errors
    return dict(qualified=qualified,
                wall_seconds_per_delivery=_divide(total("wall_seconds"), qualified),
                tokens_per_delivery=_divide(total("total_tokens"), qualified),
                first_pass_rate=total("first_pass") / len(rows),
                final_error_rate=errors / len(rows))


def compare(path):
    """有缺测时保留仍可计算的指标。任何配对错误都会使整组比较失效。"""
    try:
        cases = _pairs(path)
        groups = {g: _summary([pair[g] for pair in cases.values()]) for g in GROUPS}
        factors = {k: _divide(groups["baseline"][k], groups["candidate"][k])
                   if groups["baseline"][k] else None for k in METRICS}
        return dict(status="ok", cases=len(cases), **groups, baseline_over_candidate=factors)
    except ValueError as exc:
        return dict(status="unknown", reason=str(exc))
    except OverflowError:
        return dict(status="unknown", reason="数值超出可计算范围")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("usage", "compare", "deepseek"))
    parser.add_argument("path", help="UTF-8 JSONL 文件")
    args = parser.parse_args()
    if args.command == "deepseek":
        try:
            with open(args.path,encoding="utf-8-sig") as file:
                obj=json.load(file,object_pairs_hook=_object,parse_constant=_invalid_constant)
            report=normalize_deepseek(obj.get("usage",obj) if isinstance(obj,dict) else None)
        except (ValueError,RecursionError,OSError):
            report=_unknown("无法读取有效 JSON")
    else:
        report = (examine if args.command == "usage" else compare)(args.path)
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    sys.exit(0 if report["status"] == "ok" else 1)
