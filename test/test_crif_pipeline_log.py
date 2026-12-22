import importlib.util
import sys
import unittest
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] / "skills" / "crif-comparison-pipeline" /
          "scripts" / "diagnose_crif_pipeline_log.py")
SPEC = importlib.util.spec_from_file_location("diagnose_crif_pipeline_log", SCRIPT)
DIAGNOSTIC = importlib.util.module_from_spec(SPEC)
sys.dont_write_bytecode = True
SPEC.loader.exec_module(DIAGNOSTIC)


class CrifPipelineLogTest(unittest.TestCase):
    def test_generic_script_failure_is_not_mislabeled_as_pr_failure(self):
        result = DIAGNOSTIC.analyze_text("Compare CRIFs\nscript returned exit code 1")
        categories = [finding["category"] for finding in result["findings"]]
        self.assertNotIn("PR/commit failure", categories)
        self.assertNotIn("Legacy PR/commit failure", categories)

    def test_legacy_push_failure_is_still_identified(self):
        result = DIAGNOSTIC.analyze_text("git push origin failed: denied")
        categories = [finding["category"] for finding in result["findings"]]
        self.assertIn("Legacy PR/commit failure", categories)


if __name__ == "__main__":
    unittest.main()