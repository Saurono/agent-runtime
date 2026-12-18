"""全部数据为模拟输入。"""

import json
import tempfile
import unittest
from pathlib import Path

from meter import compare, examine, normalize_deepseek


DONE = {"type": "turn.completed", "usage": {"input_tokens": 40, "output_tokens": 8}}
BASE = dict(group="baseline", case="A", task="任务甲", acceptance="套件一",
            wall_seconds=10, total_tokens=200, first_pass=True, final_error=False)
CANDIDATE = dict(BASE, group="candidate")


class MeterTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "模拟.jsonl"

    def stream(self, *rows):
        lines = [r if isinstance(r, str) else json.dumps(r) for r in rows]
        self.path.write_text("\n".join(lines), encoding="utf-8-sig")
        return self.path

    def assertUnknown(self, result):
        self.assertEqual(result["status"], "unknown")
        self.assertTrue(result["reason"])
        for key in ("input", "output", "cached", "total", "uncached_plus_output"):
            self.assertIsNone(result[key])

    def test_only_completed_usage(self):
        usage = dict(DONE["usage"], cached_input_tokens=15, cache_write_input_tokens=0,
                     reasoning_output_tokens=5)
        path = self.stream({"type": "thread.started", "thread_id": "t"},
                           {"type": "turn.started"},
                           {"type": "item.completed", "usage": usage},
                           dict(DONE, usage=usage))
        self.assertEqual(examine(path), dict(status="ok", reason=None, input=40,
                                             output=8, total=48, cached=15, uncached_plus_output=33))

    def test_missing_cache_is_not_zero(self):
        result = examine(self.stream(DONE))
        self.assertEqual(result["total"], 48)
        self.assertIsNone(result["cached"])
        self.assertIsNone(result["uncached_plus_output"])
        usage = dict(DONE["usage"], cached_input_tokens=0)
        self.assertEqual(examine(self.stream(dict(DONE, usage=usage)))["uncached_plus_output"], 48)

    def test_incomplete_bad_failed_or_mixed_stream(self):
        started = {"type": "turn.started"}
        thread = {"type": "thread.started", "thread_id": "1"}
        for rows in ([], [started], [started, started, DONE], [thread, thread, DONE],
                     [thread, dict(DONE, thread_id="2")], [DONE, DONE], [DONE, started],
                     [dict(started, pid=1), dict(DONE, pid=2)], [dict(DONE, status="incomplete")],
                     [{"type": "error"}, DONE], [{"type": "turn.failed"}, DONE],
                     ["{", DONE], [DONE, "[]"], ['{"type":1,"type":2}', DONE],
                     [{"type": "token_count"}, DONE], [{"type": "turn.completed"}]):
            with self.subTest(rows=rows):
                self.assertUnknown(examine(self.stream(*rows)))

    def test_bad_usage(self):
        for usage in (None, {}, {"input_tokens": 3}, {"output_tokens": 3},
                      *(dict(DONE["usage"], **{key: x}) for key in
                        ("input_tokens", "output_tokens", "cached_input_tokens")
                        for x in (-1, 0.1, "7", True, float("nan"))),
                      dict(DONE["usage"], cached_input_tokens=41)):
            with self.subTest(usage=usage):
                self.assertUnknown(examine(self.stream(dict(DONE, usage=usage))))

    def test_unreadable(self):
        self.assertUnknown(examine(self.path))
        self.path.write_bytes(b"\xff")
        self.assertUnknown(examine(self.path))

    def test_deepseek(self):
        usage = dict(prompt_tokens=20, completion_tokens=5)
        self.assertIsNone(normalize_deepseek(usage)["cached"])
        full = dict(usage, prompt_cache_hit_tokens=12, prompt_cache_miss_tokens=8, total_tokens=25)
        self.assertEqual(normalize_deepseek(full), dict(status="ok", reason=None, input=20,
                                                       output=5, cached=12, total=25, uncached_plus_output=13))
        for invalid in (None, {}, dict(full, prompt_cache_hit_tokens=21),
                        dict(full, prompt_cache_miss_tokens=9), dict(full, total_tokens=24)):
            self.assertUnknown(normalize_deepseek(invalid))

    def test_demo_counts_failure_cost_and_zero_errors(self):
        report = compare(Path(__file__).resolve().parents[1]/"src"/"pairs.demo.jsonl")
        self.assertEqual(report["cases"], 2)
        self.assertEqual(report["baseline"], dict(qualified=1, wall_seconds_per_delivery=100,
                                                 tokens_per_delivery=2000, first_pass_rate=0.5,
                                                 final_error_rate=0.5))
        self.assertEqual(report["candidate"]["tokens_per_delivery"], 600)
        self.assertEqual(report["candidate"]["final_error_rate"], 0)
        self.assertEqual(report["baseline_over_candidate"]["wall_seconds_per_delivery"], 2.5)
        self.assertIsNone(report["baseline_over_candidate"]["final_error_rate"])

    def test_no_delivery(self):
        failed = dict(CANDIDATE, first_pass=False, final_error=True)
        report = compare(self.stream(failed, BASE))
        self.assertEqual(report["candidate"]["qualified"], 0)
        self.assertEqual(report["candidate"]["final_error_rate"], 1)
        self.assertIsNone(report["candidate"]["wall_seconds_per_delivery"])
        self.assertIsNone(report["candidate"]["tokens_per_delivery"])
        self.assertTrue(all(x is None for x in report["baseline_over_candidate"].values()))

    def test_missing_or_zero_measurement(self):
        for value in (0, None):
            report = compare(self.stream(BASE, dict(CANDIDATE, total_tokens=value)))
            self.assertEqual(report["candidate"]["tokens_per_delivery"], value)
            self.assertIsNone(report["baseline_over_candidate"]["tokens_per_delivery"])
            self.assertEqual(report["baseline_over_candidate"]["wall_seconds_per_delivery"], 1)

    def test_partial_measurement_is_never_summed(self):
        report = compare(self.stream(BASE, CANDIDATE, dict(BASE, case="B", wall_seconds=None),
                                     dict(CANDIDATE, case="B", total_tokens=None)))
        self.assertIsNone(report["baseline"]["wall_seconds_per_delivery"])
        self.assertIsNone(report["candidate"]["tokens_per_delivery"])
        self.assertEqual(report["baseline"]["tokens_per_delivery"], 200)
        self.assertEqual(report["candidate"]["wall_seconds_per_delivery"], 10)
        self.assertIsNone(report["baseline_over_candidate"]["wall_seconds_per_delivery"])
        self.assertIsNone(report["baseline_over_candidate"]["tokens_per_delivery"])

    def test_invalid_pair(self):
        for rows in ([], [BASE], [BASE, CANDIDATE, BASE], [BASE, CANDIDATE, "bad"],
                     *([BASE, dict(CANDIDATE, **change)] for change in
                       [dict(case="B"), dict(task="另一任务"), dict(acceptance="另一标准"),
                        dict(group="other"), dict(first_pass=1), dict(final_error=None),
                        dict(total_tokens=False), dict(wall_seconds=-1), dict(wall_seconds=float("inf"))])):
            with self.subTest(rows=rows):
                report = compare(self.stream(*rows))
                self.assertEqual(report["status"], "unknown")
                self.assertNotIn("baseline_over_candidate", report)
