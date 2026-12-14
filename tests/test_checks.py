import unittest
from pathlib import Path
from tools.check import check_case, read, verify


class Checks(unittest.TestCase):
    def setUp(self):
        self.case = read("examples/demo-car/case.json")

    def test_unverified(self):
        self.case["shots"][0][3] = "power"
        with self.assertRaisesRegex(ValueError, "unverified"):
            check_case(self.case)

    def test_no_evidence(self):
        self.case["actions"].clear()
        with self.assertRaisesRegex(ValueError, "evidence"):
            check_case(self.case)

    def test_missing_asset(self):
        del self.case["assets"]["A1"]
        with self.assertRaisesRegex(ValueError, "source"):
            check_case(self.case)

    def test_changed_file(self):
        with self.assertRaisesRegex(ValueError, "changed"):
            verify(Path(__file__), "0" * 64)
