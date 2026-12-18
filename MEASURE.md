# 单卡计量与配对评估

在此目录用 Python 3.11 运行。文件为 UTF-8 JSONL，每行一个对象。命令输出 JSON，`ok` 退出 0，`unknown` 退出 1 并给出 `reason`。示例均为模拟数据，不能据此推断实际提速或节省。

## 单次用量

`python -B meter.py usage file.jsonl` 调用 `examine(path)`。每次执行独占一个文件，保留原始事件顺序。最小示例如下。

```json
{"type":"turn.completed","usage":{"input_tokens":40,"cached_input_tokens":15,"output_tokens":8}}
```

只取唯一且位于末尾的 `turn.completed.usage`。允许前置的 `thread.started`、`turn.started` 和条目事件。坏行、重复键、失败、未知事件、标识冲突、无完成或用量无效均返回未知，各计数为 `null`。无法从无标识的片段识别所有混流，也无法仅凭事件确认进程退出码或验收结果。

`input` 已包含 `cached`。样例的 `total` 为输入加输出，共 48。扣除缓存的 `uncached_plus_output` 为 33。未报缓存时这两个缓存相关字段均为 `null`，总量仍可用。计数须为非负整数，缓存不得超过输入。

`normalize_deepseek(usage_dict)` 离线读取响应中的 `usage`。输入、输出、缓存分别来自 `prompt_tokens`、`completion_tokens`、`prompt_cache_hit_tokens`。如有 `total_tokens`，核对输入输出之和。命中和未命中量 `prompt_cache_miss_tokens` 齐备时，两者之和须等于输入。

Windows 执行器的模型元数据启动提示和已恢复的 Reconnecting 事件允许出现在完成前。完成后仍有事件、真正的 turn.failed、额度错误和无完成记录都不回填。reconnects 是提示次数，不代表失败的任务数。重连不改变已报告的 token，也不能由此推出节约的时间。

可直接运行 `python -B meter.py deepseek response.json`。输入为单个响应或 usage 对象。保存原始响应前请去掉业务内容。字段见 [DeepSeek 缓存说明](https://api-docs.deepseek.com/guides/kv_cache/)。

## 配对比较

`python -B meter.py compare pairs.demo.jsonl` 调用 `compare(path)`。每个 `case` 恰有两行，`group` 分别为 `baseline` 和 `candidate`。两行的任务版本 `task` 与验收标准版本 `acceptance` 须逐字一致。配对标识均为非空字符串。缺对、重复或字段非法会使整次比较无效。

- `wall_seconds` 是该任务从启动到最终验收的墙钟秒数，`total_tokens` 是同期总用量。两者均含重试、返工及失败成本。缺测写 `null` 或省略该字段，整组对应指标留空。并行任务不能将重叠时段相加当作整批墙钟时间。
- `first_pass` 和 `final_error` 是必填布尔值，分别表示首验通过和最终仍有错误。未交付计为最终错误。对应比率均以本组全部任务为分母。
- `qualified` 为最终无错误的任务数。组内全部用时和全部 token 分别除以合格数，得到每个合格交付物的成本。无合格交付时两项均为 `null`。
- `baseline_over_candidate` 逐项计算基线值除以候选值。任一侧为零或缺测时该项为 `null`。示例中基线与候选每份合格交付分别耗时 100 和 40 秒，候选最终错误率为零，因此不报告错误率倍数。
