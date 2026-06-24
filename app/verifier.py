from __future__ import annotations

from itertools import combinations
from typing import Sequence

from app.models import (
    CoverageFailureExample,
    CoverageMode,
    InvalidGroupIssue,
    SolveRequest,
    VerificationReport,
)


def verify_solution(
    request: SolveRequest,
    groups: Sequence[Sequence[int]],
    max_examples: int = 8,
    max_missing_subsets: int = 6,
) -> VerificationReport:
    selected_numbers = tuple(sorted(request.numbers))
    selected_set = set(selected_numbers)
    seen_groups: set[tuple[int, ...]] = set()
    valid_groups: list[tuple[int, ...]] = []
    invalid_groups: list[InvalidGroupIssue] = []
    duplicate_group_count = 0

    for group_index, raw_group in enumerate(groups, start=1):
        group = [int(value) for value in raw_group]
        normalized = tuple(sorted(group))
        reasons: list[str] = []

        if len(group) != request.k:
            reasons.append(f"Expected exactly k={request.k} numbers.")
        if len(set(group)) != len(group):
            reasons.append("Group contains repeated numbers.")

        outside_numbers = sorted(value for value in set(group) if value not in selected_set)
        if outside_numbers:
            reasons.append(f"Numbers outside selected set: {outside_numbers}.")

        if normalized in seen_groups:
            duplicate_group_count += 1
            reasons.append("Duplicate result group.")

        if reasons:
            invalid_groups.append(
                InvalidGroupIssue(
                    group_index=group_index,
                    group=group,
                    reasons=reasons,
                )
            )
            continue

        seen_groups.add(normalized)
        valid_groups.append(normalized)

    covered_s_subsets: set[tuple[int, ...]] = set()
    for group in valid_groups:
        covered_s_subsets.update(tuple(subset) for subset in combinations(group, request.s))

    j_groups = [tuple(group) for group in combinations(selected_numbers, request.j)]
    satisfied_j_group_count = 0
    covered_units = 0
    required_units = 0
    missing_examples: list[CoverageFailureExample] = []

    for j_group in j_groups:
        s_subsets = [tuple(subset) for subset in combinations(j_group, request.s)]
        required_count = required_subset_count(request, len(s_subsets))
        required_units += required_count

        covered_count = 0
        missing_subsets: list[tuple[int, ...]] = []
        for subset in s_subsets:
            if subset in covered_s_subsets:
                covered_count += 1
            elif len(missing_subsets) < max_missing_subsets:
                missing_subsets.append(subset)

        covered_units += min(required_count, covered_count)
        if covered_count >= required_count:
            satisfied_j_group_count += 1
        elif len(missing_examples) < max_examples:
            missing_examples.append(
                CoverageFailureExample(
                    j_group=list(j_group),
                    required_count=required_count,
                    covered_count=covered_count,
                    missing_subsets=[list(subset) for subset in missing_subsets],
                )
            )

    failed_j_group_count = len(j_groups) - satisfied_j_group_count
    is_valid = not invalid_groups and failed_j_group_count == 0
    coverage_rate = covered_units / required_units if required_units else 1.0

    return VerificationReport(
        is_valid=is_valid,
        status="PASS" if is_valid else "FAIL",
        checked_group_count=len(groups),
        valid_group_count=len(valid_groups),
        invalid_group_count=len(invalid_groups),
        duplicate_group_count=duplicate_group_count,
        j_group_count=len(j_groups),
        satisfied_j_group_count=satisfied_j_group_count,
        failed_j_group_count=failed_j_group_count,
        required_units=required_units,
        covered_units=covered_units,
        coverage_rate=round(coverage_rate, 6),
        invalid_groups=invalid_groups,
        missing_examples=missing_examples,
    )


def required_subset_count(request: SolveRequest, subset_count: int) -> int:
    if request.mode == CoverageMode.ONE:
        return 1
    if request.mode == CoverageMode.AT_LEAST_T:
        return request.quota or 1
    return subset_count
