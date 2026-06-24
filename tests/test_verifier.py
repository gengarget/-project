from __future__ import annotations

import unittest

from app.models import CoverageMode, SolveRequest, SolverProfile
from app.verifier import verify_solution


class VerificationReportTests(unittest.TestCase):
    def build_request(self) -> SolveRequest:
        return SolveRequest(
            m=45,
            n=7,
            k=6,
            j=5,
            s=5,
            mode=CoverageMode.ALL,
            profile=SolverProfile.FAST,
            numbers=[1, 2, 3, 4, 5, 6, 7],
            allow_exact=False,
        )

    def test_valid_solution_reports_pass(self) -> None:
        report = verify_solution(
            self.build_request(),
            groups=[
                [1, 2, 3, 4, 5, 7],
                [1, 2, 3, 4, 6, 7],
                [1, 2, 3, 5, 6, 7],
                [1, 2, 4, 5, 6, 7],
                [1, 3, 4, 5, 6, 7],
                [2, 3, 4, 5, 6, 7],
            ],
        )

        self.assertTrue(report.is_valid)
        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.failed_j_group_count, 0)
        self.assertEqual(report.covered_units, report.required_units)
        self.assertEqual(report.invalid_group_count, 0)

    def test_missing_coverage_reports_fail_with_examples(self) -> None:
        report = verify_solution(
            self.build_request(),
            groups=[
                [1, 2, 3, 4, 5, 7],
                [1, 2, 3, 4, 6, 7],
            ],
        )

        self.assertFalse(report.is_valid)
        self.assertEqual(report.status, "FAIL")
        self.assertGreater(report.failed_j_group_count, 0)
        self.assertGreater(len(report.missing_examples), 0)

    def test_invalid_groups_report_fail(self) -> None:
        report = verify_solution(
            self.build_request(),
            groups=[
                [1, 2, 3, 4, 5, 7],
                [1, 2, 3, 4, 5, 7],
                [1, 1, 2, 3, 4, 5],
                [1, 2, 3, 4, 5, 99],
            ],
        )

        self.assertFalse(report.is_valid)
        self.assertEqual(report.duplicate_group_count, 1)
        self.assertEqual(report.invalid_group_count, 3)


if __name__ == "__main__":
    unittest.main()
