import unittest

from research.synthetic_benchmark import make_synthetic_cohort, run_benchmark


class SyntheticBenchmarkTests(unittest.TestCase):
    def test_fixture_is_deterministic_and_explicitly_synthetic(self):
        first = make_synthetic_cohort(participants=30, days=8, seed=7)
        second = make_synthetic_cohort(participants=30, days=8, seed=7)
        self.assertTrue(first.equals(second))
        self.assertTrue(first["synthetic"].all())
        self.assertEqual(first["participant_id"].nunique(), 30)
        self.assertEqual(len(first), 240)

    def test_benchmark_never_leaks_participants_or_claims_research_result(self):
        report = run_benchmark()
        self.assertFalse(report["research_result"])
        self.assertEqual(report["data_origin"], "fully_simulated_synthetic_fixture")
        self.assertEqual(report["raw_synthetic_records"], 2400)
        self.assertEqual(report["simulated_participants"], 150)
        self.assertEqual(report["participant_overlap"], 0)
        self.assertEqual(report["test_participants"], 30)
        self.assertEqual(set(report["models"]), {
            "Random Forest", "Decision Tree", "Logistic Regression", "Neural network baseline"
        })
        for metrics in report["models"].values():
            self.assertGreaterEqual(metrics["accuracy"], 0)
            self.assertLessEqual(metrics["accuracy"], 1)
            self.assertGreaterEqual(metrics["macro_f1"], 0)
            self.assertLessEqual(metrics["macro_f1"], 1)


if __name__ == "__main__":
    unittest.main()
