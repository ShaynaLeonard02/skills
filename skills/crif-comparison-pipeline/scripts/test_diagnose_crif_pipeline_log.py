import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("diagnose_crif_pipeline_log.py")


class DiagnoseCrifPipelineLogTest(unittest.TestCase):
    def load_module(self):
        spec = importlib.util.spec_from_file_location("diagnose_crif_pipeline_log", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_extracts_report_and_known_failures(self):
        module = self.load_module()
        log = """
Checking out Revision c4cc1afb5
[Pipeline] { (Identify step)
Could not find credentials entry with ID 'sys_sysfw2_win_cred'
ERROR: Could not resolve the step URL; see the report for details
Finished: FAILURE
"""
        result = module.analyze_text(log)
        self.assertEqual(result["revision"], "c4cc1afb5")
        self.assertIn("Could not find credentials entry", result["summary"])
        self.assertEqual(result["result"], "FAILURE")


if __name__ == "__main__":
    unittest.main()
