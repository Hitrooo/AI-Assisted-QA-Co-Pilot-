import os
import tempfile
import unittest
from src.requirements_analyzer import analyze_story, run_requirements_analysis
from src.defect_predictor import run_defect_prediction


class TestQACopilot(unittest.TestCase):
    def test_flags_missing_acceptance_criteria_and_ambiguity(self):
        story = {
            "id": "CRM-999",
            "title": "Fast Case Routing",
            "module": "Customer Service",
            "description": "Route cases fast with a user-friendly alert.",
            "acceptance_criteria": [],
        }
        result = analyze_story(story)
        self.assertLess(result["readiness_score"], 100)
        joined = " ".join(result["findings"])
        self.assertIn("Missing Acceptance Criteria", joined)
        self.assertIn("AMBIGUITY", joined)
        self.assertEqual(len(result["scenarios"]), 3)

    def test_end_to_end_requirements_exports(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            report = run_requirements_analysis("data/sample_user_stories.json", tmpdir)
            self.assertEqual(report["stories_analyzed"], 3)
            self.assertTrue(os.path.exists(report["rtm_file"]))
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "features", "CRM-101.feature")))

    def test_end_to_end_defect_prediction_and_rca_brief(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            res = run_defect_prediction("data/sample_jira_defects.csv", tmpdir)
            top = res["analysis"]["component_risk_ranking"][0]
            self.assertEqual(top["component"], "Dataverse Integration")
            self.assertEqual(top["risk_tier"], "HIGH")
            self.assertTrue(os.path.exists(res["rca_brief"]))


if __name__ == "__main__":
    unittest.main()
