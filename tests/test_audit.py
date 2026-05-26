"""audit.py — 정적 9룰 + taxonomy SSOT + 단일모드 스캔 회귀 테스트."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from audit import (  # noqa: E402
    load_taxonomy, build_taxonomy_meta, analyze_skill_md, normalize_model,
    grep_count, grep_bool, run_audit, rule_R1_model_tier,
    AgentSummary, ALL_RULES, RULE_TO_CATEGORY, TAXONOMY_FALLBACK,
)


class TestHelpers(unittest.TestCase):
    def test_normalize_model(self):
        self.assertEqual(normalize_model("opus"), "opus")
        self.assertEqual(normalize_model("claude-3-opus"), "opus")
        self.assertEqual(normalize_model("Sonnet"), "sonnet")
        self.assertEqual(normalize_model("HAIKU"), "haiku")
        self.assertEqual(normalize_model(""), "none")

    def test_grep_count_and_bool(self):
        text = "model: opus\nmodel: opus\nmodel: sonnet"
        self.assertEqual(grep_count(text, r"opus"), 2)
        self.assertTrue(grep_bool(text, r"sonnet"))
        self.assertFalse(grep_bool(text, r"haiku"))


class TestTaxonomySSOT(unittest.TestCase):
    def test_load_taxonomy_finds_references_json(self):
        """회귀: 이전엔 _workspace/03_patterns/ 만 탐색 → 항상 빈 dict."""
        tax = load_taxonomy()
        self.assertTrue(tax, "references/taxonomy.json 을 로드해야 함")
        self.assertIn("categories", tax)

    def test_build_meta_uses_ssot_sources(self):
        meta = build_taxonomy_meta(load_taxonomy())
        # taxonomy.json C1.1 sources_external 이 fallback(5개) 이상으로 반영
        self.assertGreaterEqual(
            len(meta["R1"]["sources"]), len(TAXONOMY_FALLBACK["R1"]["sources"])
        )

    def test_build_meta_empty_falls_back(self):
        meta = build_taxonomy_meta({})
        self.assertEqual(meta["R1"]["sources"], TAXONOMY_FALLBACK["R1"]["sources"])

    def test_rule_to_category_covers_all_rules(self):
        for r in ALL_RULES:
            self.assertIn(r, RULE_TO_CATEGORY)


class TestSkillScan(unittest.TestCase):
    def test_analyze_skill_md_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = Path(tmp) / "SKILL.md"
            sm.write_text("# x\n## MODE 1\n결정 트리\n```\ncode\n```", encoding="utf-8")
            d = analyze_skill_md("x", sm)
            self.assertEqual(d["name"], "x")
            self.assertGreaterEqual(d["phase_count"], 1)
            self.assertGreaterEqual(d["decision_tree_count"], 1)

    def test_single_harness_scans_only_target(self):
        """회귀(핵심): 단일 하네스 모드가 형제 디렉토리를 스캔하면 안 됨.
        이전 버그 — skill_path.parent.parent 로 repo 전체를 감사."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            target = base / "myharness"     # 하이픈 없음 → 홈 prefix 스캔 회피
            target.mkdir()
            (target / "SKILL.md").write_text("# my\n## MODE 1\n결정 트리\nok", encoding="utf-8")
            sibling = base / "otherproject"
            sibling.mkdir()
            (sibling / "SKILL.md").write_text("bloat " * 5000, encoding="utf-8")
            report = run_audit(target, ALL_RULES)
            names = [s["name"] for s in report.skill_summaries]
            self.assertEqual(len(report.skill_summaries), 1,
                             f"target SKILL.md 하나만 평가해야: {names}")
            self.assertEqual(report.skill_summaries[0]["name"], "myharness")
            self.assertNotIn("otherproject", names)


class TestRuleR1(unittest.TestCase):
    def _agent(self, model, size=6000, det=0, code=0, writer=False):
        return AgentSummary(name="a.md", path="a.md", model=model, size=size,
                            det_kw_count=det, code_split_count=code, is_writer=writer)

    def test_all_opus_fails(self):
        agents = [self._agent("opus") for _ in range(5)]
        f = rule_R1_model_tier(agents, TAXONOMY_FALLBACK, Path("."))
        self.assertEqual(f.decision, "FAIL")

    def test_mixed_tiers_not_fail(self):
        agents = [self._agent("opus"), self._agent("sonnet"), self._agent("haiku"),
                  self._agent("sonnet"), self._agent("haiku")]
        f = rule_R1_model_tier(agents, TAXONOMY_FALLBACK, Path("."))
        self.assertIn(f.decision, ("PASS", "WARN"))

    def test_no_agents_na(self):
        f = rule_R1_model_tier([], TAXONOMY_FALLBACK, Path("."))
        self.assertEqual(f.decision, "N/A")


class TestKoreanKeywords(unittest.TestCase):
    def test_deterministic_korean_with_josa(self):  # L1 — 조사 붙어도 매칭
        import re
        from audit import DETERMINISTIC_KEYWORDS
        text = "이 작업은 1:1 매핑을 결정적 변환으로 처리하고 해시값을 계산한다"
        hits = sum(1 for kw in DETERMINISTIC_KEYWORDS if re.search(kw, text, re.IGNORECASE))
        self.assertGreaterEqual(hits, 2)


class TestR3ThreeState(unittest.TestCase):
    def _harness(self, names):
        from audit import HarnessSummary
        return HarnessSummary(name="x", agent_count=len(names), agent_names=names)

    def test_role_tier_unknown_when_no_agents(self):  # H3 — 검증불가는 None(met 제외)
        from audit import _check_role_tier_mix
        state, _ = _check_role_tier_mix(self._harness(["a", "b", "c", "d", "e"]), [])
        self.assertIsNone(state)

    def test_role_tier_false_when_single_model(self):  # H3 — 단일 모델은 False(missing)
        from audit import _check_role_tier_mix
        names = ["a", "b", "c", "d", "e"]
        agents = [AgentSummary(name=f"{n}.md", path=f"{n}.md", model="opus", size=100,
                               det_kw_count=0, code_split_count=0, is_writer=False)
                  for n in names]
        state, _ = _check_role_tier_mix(self._harness(names), agents)
        self.assertIs(state, False)


if __name__ == "__main__":
    unittest.main()
