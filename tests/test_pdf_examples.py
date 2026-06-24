from __future__ import annotations

import unittest

from app.coverage import build_context, candidate_masks, candidate_sparse_hits, candidate_sparse_masks, merge_state
from app.models import CoverageMode, SolveRequest, SolverProfile
from app.solver import solve_request, validate_solution


class PdfExampleCoverageTests(unittest.TestCase):
    def assert_valid_minimal_solution(
        self,
        numbers: list[int],
        k: int,
        j: int,
        s: int,
        mode: CoverageMode,
        groups: list[list[int]],
        quota: int | None = None,
        require_minimal: bool = True,
    ) -> None:
        context = build_context(numbers=numbers, k=k, j=j, s=s, mode=mode, quota=quota)
        self.assertTrue(validate_solution(groups, context))
        if require_minimal:
            for index in range(len(groups)):
                trial = groups[:index] + groups[index + 1 :]
                self.assertFalse(validate_solution(trial, context))

    def test_example_1_all_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7],
            k=6,
            j=5,
            s=5,
            mode=CoverageMode.ALL,
            groups=[
                [1, 2, 3, 4, 5, 7],
                [1, 2, 3, 4, 6, 7],
                [1, 2, 3, 5, 6, 7],
                [1, 2, 4, 5, 6, 7],
                [1, 3, 4, 5, 6, 7],
                [2, 3, 4, 5, 6, 7],
            ],
        )

    def test_example_3_all_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            k=6,
            j=4,
            s=4,
            mode=CoverageMode.ALL,
            groups=[
                [1, 2, 3, 4, 7, 8],
                [1, 2, 3, 5, 7, 8],
                [1, 2, 3, 6, 7, 8],
                [1, 2, 4, 5, 6, 7],
                [1, 3, 4, 5, 6, 8],
                [2, 3, 4, 5, 6, 8],
                [3, 4, 5, 6, 7, 8],
            ],
        )

    def test_example_2_all_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            k=6,
            j=5,
            s=5,
            mode=CoverageMode.ALL,
            groups=[
                [1, 2, 3, 4, 6, 7],
                [1, 2, 3, 4, 5, 8],
                [1, 2, 3, 5, 6, 8],
                [1, 2, 3, 5, 7, 8],
                [1, 2, 4, 5, 6, 7],
                [1, 2, 4, 6, 7, 8],
                [1, 3, 4, 5, 6, 8],
                [1, 3, 5, 6, 7, 8],
                [1, 3, 4, 5, 7, 8],
                [2, 3, 4, 6, 7, 8],
                [2, 3, 4, 5, 6, 7],
                [2, 4, 5, 6, 7, 8],
            ],
        )

    def test_example_4_all_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8, 9],
            k=6,
            j=4,
            s=4,
            mode=CoverageMode.ALL,
            groups=[
                [1, 2, 3, 4, 5, 9],
                [1, 2, 3, 5, 7, 8],
                [1, 2, 3, 6, 8, 9],
                [1, 2, 4, 5, 6, 7],
                [1, 2, 4, 7, 8, 9],
                [1, 3, 4, 5, 6, 8],
                [1, 3, 4, 6, 7, 9],
                [1, 5, 6, 7, 8, 9],
                [2, 3, 4, 6, 7, 8],
                [2, 3, 5, 6, 7, 9],
                [2, 4, 5, 6, 8, 9],
                [3, 4, 5, 7, 8, 9],
            ],
        )

    def test_example_5_one_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            k=6,
            j=6,
            s=5,
            mode=CoverageMode.ONE,
            groups=[
                [1, 2, 3, 5, 7, 8],
                [1, 2, 4, 6, 7, 8],
                [1, 3, 4, 5, 6, 8],
                [2, 3, 4, 5, 6, 7],
            ],
        )

    def test_example_6_at_least_four_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            k=6,
            j=6,
            s=5,
            mode=CoverageMode.AT_LEAST_T,
            quota=4,
            groups=[
                [1, 2, 4, 6, 7, 8],
                [1, 2, 3, 5, 6, 7],
                [1, 3, 4, 5, 7, 8],
                [1, 2, 3, 4, 6, 8],
                [2, 3, 4, 5, 6, 8],
                [2, 3, 4, 5, 7, 8],
                [1, 2, 5, 6, 7, 8],
                [1, 3, 4, 5, 6, 7],
                [1, 3, 4, 6, 7, 8],
                [1, 2, 3, 4, 5, 6],
            ],
            require_minimal=False,
        )

    def test_example_7_one_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8, 9],
            k=6,
            j=5,
            s=4,
            mode=CoverageMode.ONE,
            groups=[
                [1, 2, 4, 6, 7, 8],
                [1, 3, 5, 7, 8, 9],
                [2, 3, 4, 5, 6, 9],
            ],
        )

    def test_example_8_one_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            k=6,
            j=6,
            s=4,
            mode=CoverageMode.ONE,
            groups=[
                [1, 2, 5, 7, 9, 10],
                [1, 3, 5, 7, 8, 10],
                [2, 3, 4, 6, 8, 9],
            ],
        )

    def test_example_9_one_mode(self) -> None:
        self.assert_valid_minimal_solution(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
            k=6,
            j=6,
            s=4,
            mode=CoverageMode.ONE,
            groups=[
                [1, 2, 4, 7, 11, 12],
                [1, 3, 4, 8, 10, 12],
                [1, 4, 5, 6, 9, 12],
                [2, 3, 7, 8, 10, 11],
                [2, 5, 6, 7, 9, 11],
                [3, 5, 6, 8, 9, 10],
            ],
        )

    def test_at_least_t_counts_distinct_subsets_only(self) -> None:
        context = build_context(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            k=6,
            j=5,
            s=4,
            mode=CoverageMode.AT_LEAST_T,
            quota=2,
        )
        effect_one = candidate_masks([1, 2, 3, 4, 6, 7], context)
        effect_two = candidate_masks([1, 2, 3, 4, 6, 8], context)
        self.assertIsInstance(effect_one, list)
        self.assertIsInstance(effect_two, list)

        target_index = context.j_groups.index((1, 2, 3, 4, 5))
        state = [0] * len(context.j_groups)
        state = merge_state(state, effect_one, context)
        self.assertEqual(state[target_index].bit_count(), 1)

        state = merge_state(state, effect_two, context)
        self.assertEqual(state[target_index].bit_count(), 1)

    def test_sparse_at_least_t_effect_matches_dense_effect(self) -> None:
        context = build_context(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            k=6,
            j=6,
            s=5,
            mode=CoverageMode.AT_LEAST_T,
            quota=4,
        )
        dense_effect = candidate_masks([1, 2, 3, 4, 5, 6], context)
        sparse_effect = candidate_sparse_masks([1, 2, 3, 4, 5, 6], context)
        self.assertIsInstance(dense_effect, list)

        dense_nonzero = tuple((index, mask) for index, mask in enumerate(dense_effect) if mask > 0)
        self.assertEqual(sparse_effect, dense_nonzero)

    def test_sparse_one_effect_matches_dense_effect(self) -> None:
        context = build_context(
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            k=6,
            j=6,
            s=5,
            mode=CoverageMode.ONE,
        )
        dense_effect = candidate_masks([1, 2, 3, 4, 5, 6], context)
        sparse_hits = candidate_sparse_hits([1, 2, 3, 4, 5, 6], context)
        self.assertIsInstance(dense_effect, list)

        dense_nonzero = tuple(index for index, mask in enumerate(dense_effect) if mask > 0)
        self.assertEqual(sparse_hits, dense_nonzero)

    def test_solver_handles_sparse_at_least_t_request(self) -> None:
        request = SolveRequest(
            m=45,
            n=8,
            k=6,
            j=6,
            s=5,
            mode=CoverageMode.AT_LEAST_T,
            quota=4,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            profile=SolverProfile.FAST,
            allow_exact=False,
        )
        result = solve_request(request)
        self.assertTrue(result.metadata.coverage_verified)
        self.assertGreater(len(result.groups), 0)

    def test_solver_handles_sparse_one_request(self) -> None:
        request = SolveRequest(
            m=45,
            n=8,
            k=6,
            j=6,
            s=5,
            mode=CoverageMode.ONE,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            profile=SolverProfile.FAST,
            allow_exact=False,
        )
        result = solve_request(request)
        self.assertTrue(result.metadata.coverage_verified)
        self.assertGreater(len(result.groups), 0)

    def test_solver_uses_covering_local_search_for_c13_6_5(self) -> None:
        request = SolveRequest(
            m=54,
            n=13,
            k=6,
            j=5,
            s=5,
            mode=CoverageMode.ONE,
            numbers=list(range(1, 14)),
            profile=SolverProfile.BALANCED,
            allow_exact=False,
        )
        result = solve_request(request)
        self.assertTrue(result.metadata.coverage_verified)
        self.assertEqual(len(result.groups), 245)
        self.assertEqual(result.metadata.lower_bound, 245)
        self.assertIn("covering-local-search", result.metadata.strategy)


if __name__ == "__main__":
    unittest.main()
