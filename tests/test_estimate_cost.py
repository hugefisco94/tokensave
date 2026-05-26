"""estimate_cost.py — 가격 SSOT 및 비용 추정 테스트."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from estimate_cost import (  # noqa: E402
    PRICING, estimate_cost as est, compare_all_models, estimate_scenario, SCENARIOS,
)


class TestPricing(unittest.TestCase):
    def test_models_present(self):
        for m in ("opus", "sonnet", "haiku", "python"):
            self.assertIn(m, PRICING)

    def test_tier_ordering(self):
        self.assertGreater(PRICING["opus"]["input"], PRICING["sonnet"]["input"])
        self.assertGreater(PRICING["sonnet"]["input"], PRICING["haiku"]["input"])


class TestEstimate(unittest.TestCase):
    def test_opus_basic(self):
        # 30000/1e6*5 + 5000/1e6*25 = 0.15 + 0.125 = 0.275
        self.assertAlmostEqual(est("opus", 30000, 5000).total_cost_usd, 0.275, places=3)

    def test_sonnet_input_is_60pct_of_opus(self):
        o = est("opus", 30000, 0).total_cost_usd
        s = est("sonnet", 30000, 0).total_cost_usd
        self.assertAlmostEqual(s / o, 0.6, places=2)

    def test_python_zero(self):
        self.assertEqual(est("python", 99999, 99999).total_cost_usd, 0.0)

    def test_unknown_model_raises(self):
        with self.assertRaises(ValueError):
            est("gpt-9", 100, 100)

    def test_cache_hit_reduces_cost(self):
        no_cache = est("opus", 50000, 1000).total_cost_usd
        with_cache = est("opus", 50000, 1000, cache_hit_ratio=0.9).total_cost_usd
        self.assertLess(with_cache, no_cache)

    def test_negative_tokens_raises(self):  # H4
        with self.assertRaises(ValueError):
            est("opus", -100, 100)
        with self.assertRaises(ValueError):
            est("opus", 100, -1)

    def test_cache_ratio_out_of_range_raises(self):  # H4
        with self.assertRaises(ValueError):
            est("opus", 100, 100, cache_hit_ratio=1.5)
        with self.assertRaises(ValueError):
            est("opus", 100, 100, cache_hit_ratio=-0.1)


class TestCompare(unittest.TestCase):
    def test_savings_vs_opus(self):
        c = compare_all_models(30000, 5000)
        self.assertEqual(c.savings_vs_opus["opus"]["pct_saved_vs_opus"], 0.0)
        self.assertAlmostEqual(c.savings_vs_opus["sonnet"]["pct_saved_vs_opus"], 40.0, places=0)
        self.assertEqual(c.savings_vs_opus["python"]["pct_saved_vs_opus"], 100.0)


class TestScenario(unittest.TestCase):
    def test_known_scenarios_positive_cost(self):
        for name in SCENARIOS:
            d = estimate_scenario(name)
            self.assertEqual(d["scenario"], name)
            cost = d.get("primary_cost_usd", d.get("mixed_cost_usd", 0))
            self.assertGreater(cost, 0)

    def test_unknown_scenario_raises(self):
        with self.assertRaises(ValueError):
            estimate_scenario("nonexistent-scenario")


if __name__ == "__main__":
    unittest.main()
