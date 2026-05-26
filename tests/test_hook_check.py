"""hook_check.py — PreToolUse / UserPromptSubmit 런타임 가드 테스트."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from hook_check import (  # noqa: E402
    check_pretooluse, check_userprompt, SAMPLE_PRETOOLUSE, SAMPLE_USERPROMPT,
)


class TestPreToolUse(unittest.TestCase):
    def test_deterministic_keyword_warns(self):
        warns = check_pretooluse(SAMPLE_PRETOOLUSE)
        self.assertTrue(warns)
        self.assertTrue(any("PRE-FLIGHT" in w or "model_selector" in w for w in warns))

    def test_non_task_tool_no_warn(self):
        self.assertEqual(check_pretooluse({"tool_name": "Read", "tool_input": {}}), [])

    def test_empty_payload_no_warn(self):
        self.assertEqual(check_pretooluse({}), [])


class TestUserPrompt(unittest.TestCase):
    def test_overuse_signals_warn(self):
        self.assertTrue(check_userprompt(SAMPLE_USERPROMPT))

    def test_clean_prompt_no_warn(self):
        self.assertEqual(check_userprompt({"prompt": "오늘 날씨 어때?"}), [])

    def test_huge_prompt_context_warning(self):
        warns = check_userprompt({"prompt": "x" * 30001})
        self.assertTrue(any("컨텍스트" in w for w in warns))


class TestRobustness(unittest.TestCase):
    def test_non_dict_tool_input_no_crash(self):  # H1
        payload = {"tool_name": "Task", "tool_input": "not-a-dict"}
        self.assertEqual(check_pretooluse(payload), [])

    def test_huge_prompt_no_crash(self):  # M5 — 길이 검사가 regex 보다 먼저
        warns = check_userprompt({"prompt": "5인 팀 " + "x" * 60000})
        self.assertTrue(any("컨텍스트" in w for w in warns))


if __name__ == "__main__":
    unittest.main()
