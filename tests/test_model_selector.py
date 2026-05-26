"""model_selector.py — 결정 트리(LLM 0회) 테스트."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from model_selector import select_model, apply_quality_adjustment, recommend  # noqa: E402


class TestSelectModel(unittest.TestCase):
    def _m(self, task):
        return select_model(task)[0]

    def test_deterministic_to_python(self):
        self.assertEqual(self._m("PDF에서 표 추출하고 CSV로 정규화"), "python")
        self.assertEqual(self._m("regex 변환 작업"), "python")
        self.assertEqual(self._m("BibTeX 생성"), "python")

    def test_explore_to_haiku(self):
        self.assertEqual(self._m("코드베이스 탐색"), "haiku")

    def test_architecture_to_opus(self):
        self.assertEqual(self._m("아키텍처 결정"), "opus")

    def test_opus_priority_over_haiku(self):
        # high-stake(opus) 키워드는 haiku/sonnet 검사보다 먼저 평가돼야 함
        self.assertEqual(self._m("orchestrator 역할 설계"), "opus")

    def test_code_to_sonnet(self):
        self.assertEqual(self._m("코드 작성"), "sonnet")

    def test_default_sonnet(self):
        self.assertEqual(self._m("그냥 평범한 자연어 작업 요청"), "sonnet")


class TestQualityAdjust(unittest.TestCase):
    def test_low_downgrades_opus(self):
        m, adj, _ = apply_quality_adjustment("opus", "low")
        self.assertEqual(m, "sonnet")
        self.assertTrue(adj)

    def test_high_upgrades_sonnet(self):
        m, adj, _ = apply_quality_adjustment("sonnet", "high")
        self.assertEqual(m, "opus")

    def test_python_immune_to_quality(self):
        m, adj, _ = apply_quality_adjustment("python", "high")
        self.assertEqual(m, "python")
        self.assertFalse(adj)


class TestRecommend(unittest.TestCase):
    def test_python_recommendation_zero_cost(self):
        r = recommend("CSV로 정규화", tokens=12000)
        self.assertEqual(r.recommended_model, "python")
        self.assertEqual(r.estimated_cost_usd, 0.0)
        self.assertEqual(r.cost_vs_opus_pct, 100.0)

    def test_non_opus_is_cheaper(self):
        r = recommend("코드 작성", tokens=8000)
        self.assertEqual(r.recommended_model, "sonnet")
        self.assertGreater(r.cost_vs_opus_pct, 0)

    def test_compound_task_note(self):  # H2 — 결정적+reasoning 복합 작업 2-phase 권고
        r = recommend("PDF에서 표 추출 후 아키텍처 결정", tokens=5000)
        self.assertEqual(r.recommended_model, "python")
        self.assertIn("복합 작업", r.rationale)


if __name__ == "__main__":
    unittest.main()
