from __future__ import annotations

import random
from dataclasses import dataclass
from itertools import combinations
from math import comb
from typing import Dict, Iterable, List, Sequence, Tuple

from app.models import CoverageMode


def sorted_tuple(values: Iterable[int]) -> Tuple[int, ...]:
    return tuple(sorted(values))


def generate_combinations(numbers: Sequence[int], size: int) -> List[Tuple[int, ...]]:
    return [tuple(combo) for combo in combinations(sorted(numbers), size)]


def combination_count(n: int, r: int) -> int:
    if r < 0 or r > n:
        return 0
    return comb(n, r)


@dataclass(frozen=True)
class CoverageTarget:
    source_index: int
    subset: Tuple[int, ...]


@dataclass
class CoverageContext:
    numbers: Tuple[int, ...]
    k: int
    j: int
    s: int
    k_groups: List[Tuple[int, ...]]
    j_groups: List[Tuple[int, ...]]
    s_subsets_by_j: List[List[Tuple[int, ...]]]
    requirement_count: int
    mode: CoverageMode
    quota: int
    sampled_candidates: bool
    j_group_index: Dict[Tuple[int, ...], int] | None = None
    full_cover_mask: int = 0


def uses_sparse_quota_structure(context: CoverageContext) -> bool:
    return context.mode == CoverageMode.AT_LEAST_T and context.j == context.s + 1 and context.j_group_index is not None


def uses_sparse_one_structure(context: CoverageContext) -> bool:
    return context.mode == CoverageMode.ONE and context.j == context.s + 1 and context.j_group_index is not None


def is_sparse_effect(effect: object) -> bool:
    return isinstance(effect, tuple) and (
        len(effect) == 0
        or (
            isinstance(effect[0], tuple)
            and len(effect[0]) == 2
            and isinstance(effect[0][0], int)
            and isinstance(effect[0][1], int)
        )
    )


def build_context(
    numbers: Sequence[int],
    k: int,
    j: int,
    s: int,
    mode: CoverageMode,
    quota: int | None = None,
    candidate_limit: int = 25000,
    sampled_candidate_target: int = 6000,
    dense_one_candidate_limit: int | None = None,
    force_full_candidates: bool = False,
) -> CoverageContext:
    ordered_numbers = tuple(sorted(numbers))
    j_groups = generate_combinations(ordered_numbers, j)
    s_subsets_by_j = [generate_combinations(group, s) for group in j_groups]
    resolved_quota = quota or 1

    effective_candidate_limit = candidate_limit
    if mode == CoverageMode.ONE and s == j:
        effective_candidate_limit = max(candidate_limit, dense_one_candidate_limit or 50000)

    total_candidates = combination_count(len(ordered_numbers), k)
    sampled_candidates = False if force_full_candidates else total_candidates > effective_candidate_limit
    if sampled_candidates:
        k_groups = build_sampled_candidates(
            ordered_numbers,
            k,
            target_count=sampled_candidate_target,
        )
    else:
        k_groups = generate_combinations(ordered_numbers, k)

    requirement_count = derive_requirement_count(mode, quota, s_subsets_by_j)
    return CoverageContext(
        numbers=ordered_numbers,
        k=k,
        j=j,
        s=s,
        k_groups=k_groups,
        j_groups=j_groups,
        s_subsets_by_j=s_subsets_by_j,
        requirement_count=requirement_count,
        mode=mode,
        quota=resolved_quota,
        sampled_candidates=sampled_candidates,
        j_group_index=(
            {group: index for index, group in enumerate(j_groups)}
            if s == j or (mode in {CoverageMode.ONE, CoverageMode.AT_LEAST_T} and j == s + 1)
            else None
        ),
        full_cover_mask=(
            (1 << len(j_groups)) - 1
            if (
                (mode == CoverageMode.ONE and (s == j or j == s + 1))
                or (s == j and (mode == CoverageMode.ALL or (mode == CoverageMode.AT_LEAST_T and resolved_quota == 1)))
            )
            else 0
        ),
    )


def candidate_hit_indices(
    candidate: Sequence[int],
    context: CoverageContext,
) -> Tuple[int, ...]:
    assert context.j_group_index is not None
    return tuple(context.j_group_index[subset] for subset in combinations(candidate, context.j))


def candidate_sparse_hits(
    candidate: Sequence[int],
    context: CoverageContext,
) -> Tuple[int, ...]:
    assert uses_sparse_one_structure(context)
    assert context.j_group_index is not None

    candidate_tuple = tuple(sorted(candidate))
    target_indices: set[int] = set()

    for subset in combinations(candidate_tuple, context.s):
        subset_tuple = tuple(subset)
        subset_values = set(subset_tuple)
        for extra in context.numbers:
            if extra in subset_values:
                continue
            target_group = sorted_tuple((*subset_tuple, extra))
            target_index = context.j_group_index.get(target_group)
            if target_index is not None:
                target_indices.add(target_index)

    return tuple(sorted(target_indices))


def build_sampled_candidates(
    numbers: Sequence[int],
    k: int,
    target_count: int = 6000,
) -> List[Tuple[int, ...]]:
    ordered_numbers = list(sorted(numbers))
    total = len(ordered_numbers)
    if k == total:
        return [tuple(ordered_numbers)]

    seen: set[Tuple[int, ...]] = set()
    candidates: list[Tuple[int, ...]] = []

    def add_candidate(candidate: Sequence[int]) -> None:
        key = tuple(sorted(candidate))
        if len(key) != k or len(set(key)) != k:
            return
        if key not in seen:
            seen.add(key)
            candidates.append(key)

    for start in range(total):
        window = [ordered_numbers[(start + offset) % total] for offset in range(k)]
        add_candidate(window)

    for skip in range(total):
        base = [value for index, value in enumerate(ordered_numbers) if index != skip]
        if len(base) >= k:
            add_candidate(base[:k])
            add_candidate(base[-k:])

    left = 0
    right = total - 1
    while left < right and len(candidates) < target_count:
        mixed = []
        local_left = left
        local_right = right
        while len(mixed) < k and local_left <= local_right:
            mixed.append(ordered_numbers[local_left])
            local_left += 1
            if len(mixed) < k:
                mixed.append(ordered_numbers[local_right])
                local_right -= 1
        add_candidate(mixed[:k])
        left += 1
        right -= 1

    rng = random.Random(97)
    attempts = 0
    max_attempts = max(target_count * 12, 2000)
    while len(candidates) < target_count and attempts < max_attempts:
        add_candidate(rng.sample(ordered_numbers, k))
        attempts += 1

    if len(candidates) < target_count:
        for candidate in combinations(ordered_numbers, k):
            add_candidate(candidate)
            if len(candidates) >= target_count:
                break

    return candidates


def derive_requirement_count(
    mode: CoverageMode,
    quota: int | None,
    s_subsets_by_j: Sequence[Sequence[Tuple[int, ...]]],
) -> int:
    if mode == CoverageMode.ONE:
        return len(s_subsets_by_j)
    if mode == CoverageMode.AT_LEAST_T:
        assert quota is not None
        return len(s_subsets_by_j) * quota
    return sum(len(subsets) for subsets in s_subsets_by_j)


def candidate_masks(
    candidate: Sequence[int],
    context: CoverageContext,
) -> List[int] | int:
    if context.s == context.j and context.j_group_index is not None:
        hits = candidate_hit_indices(candidate, context)
        mask = 0
        for index in hits:
            mask |= 1 << index
        return mask

    candidate_set = set(candidate)
    masks: list[int] = []
    for s_subsets in context.s_subsets_by_j:
        mask = 0
        for bit_index, subset in enumerate(s_subsets):
            if all(value in candidate_set for value in subset):
                mask |= 1 << bit_index
        masks.append(mask)
    return masks


def candidate_sparse_masks(
    candidate: Sequence[int],
    context: CoverageContext,
) -> Tuple[Tuple[int, int], ...]:
    assert uses_sparse_quota_structure(context)
    assert context.j_group_index is not None

    candidate_tuple = tuple(sorted(candidate))
    effect_map: dict[int, int] = {}

    for subset in combinations(candidate_tuple, context.s):
        subset_tuple = tuple(subset)
        subset_values = set(subset_tuple)
        for extra in context.numbers:
            if extra in subset_values:
                continue
            target_group = sorted_tuple((*subset_tuple, extra))
            target_index = context.j_group_index.get(target_group)
            if target_index is None:
                continue
            extra_position = target_group.index(extra)
            bit_index = context.j - 1 - extra_position
            effect_map[target_index] = effect_map.get(target_index, 0) | (1 << bit_index)

    return tuple(sorted(effect_map.items()))


def masks_to_satisfied_units(
    masks: Sequence[int] | int,
    context: CoverageContext,
) -> int:
    if context.mode == CoverageMode.AT_LEAST_T and is_sparse_effect(masks):
        return sum(min(context.quota, mask.bit_count()) for _, mask in masks)

    if (
        context.mode in {CoverageMode.ONE, CoverageMode.ALL}
        or (context.mode == CoverageMode.AT_LEAST_T and context.quota == 1)
    ) and isinstance(masks, int):
        return masks.bit_count()

    total = 0
    for index, mask in enumerate(masks):
        bit_total = mask.bit_count()
        if context.mode == CoverageMode.ONE:
            total += 1 if bit_total > 0 else 0
        elif context.mode == CoverageMode.AT_LEAST_T:
            total += min(context.quota, bit_total)
        else:
            total += bit_total
    return total


def is_solution_complete(masks: Sequence[int] | int, context: CoverageContext) -> bool:
    if (
        context.mode in {CoverageMode.ONE, CoverageMode.ALL}
        or (context.mode == CoverageMode.AT_LEAST_T and context.quota == 1)
    ) and isinstance(masks, int):
        return masks == context.full_cover_mask

    for index, mask in enumerate(masks):
        if context.mode == CoverageMode.ONE:
            if mask == 0:
                return False
        elif context.mode == CoverageMode.AT_LEAST_T:
            if mask.bit_count() < context.quota:
                return False
        else:
            if mask.bit_count() < len(context.s_subsets_by_j[index]):
                return False
    return True


def merge_masks(existing: Sequence[int], candidate_effect: Sequence[int]) -> List[int]:
    raise NotImplementedError("Use merge_state with context-aware semantics")


def merge_state(
    existing: Sequence[int] | int,
    candidate_effect: Sequence[int] | int,
    context: CoverageContext,
) -> List[int] | int:
    if context.mode == CoverageMode.AT_LEAST_T and is_sparse_effect(candidate_effect):
        updated = list(existing)
        for target_index, mask in candidate_effect:
            updated[target_index] |= mask
        return updated
    if (
        context.mode in {CoverageMode.ONE, CoverageMode.ALL}
        or (context.mode == CoverageMode.AT_LEAST_T and context.quota == 1)
    ) and isinstance(existing, int) and isinstance(candidate_effect, int):
        return existing | candidate_effect
    if context.mode in {CoverageMode.AT_LEAST_T, CoverageMode.ALL}:
        return [left | right for left, right in zip(existing, candidate_effect)]
    return [left + right.bit_count() for left, right in zip(existing, candidate_effect)]


def calculate_additional_units(
    existing: Sequence[int] | int,
    candidate_effect: Sequence[int] | int,
    context: CoverageContext,
) -> int:
    if context.mode == CoverageMode.AT_LEAST_T and is_sparse_effect(candidate_effect):
        additional = 0
        for target_index, new_bits in candidate_effect:
            old_mask = existing[target_index]
            merged_mask = old_mask | new_bits
            additional += min(context.quota, merged_mask.bit_count()) - min(context.quota, old_mask.bit_count())
        return additional

    if (
        context.mode in {CoverageMode.ONE, CoverageMode.ALL}
        or (context.mode == CoverageMode.AT_LEAST_T and context.quota == 1)
    ) and isinstance(existing, int) and isinstance(candidate_effect, int):
        return (candidate_effect & ~existing).bit_count()

    additional = 0
    for index, (old_mask, new_bits) in enumerate(zip(existing, candidate_effect)):
        if context.mode == CoverageMode.ONE:
            candidate_hits = new_bits.bit_count()
            additional += int(old_mask == 0 and candidate_hits > 0)
        elif context.mode == CoverageMode.AT_LEAST_T:
            merged_mask = old_mask | new_bits
            additional += min(context.quota, merged_mask.bit_count()) - min(context.quota, old_mask.bit_count())
        else:
            merged_mask = old_mask | new_bits
            old_count = old_mask.bit_count()
            merged_count = merged_mask.bit_count()
            additional += merged_count - old_count
    return additional


def exportable_targets(context: CoverageContext) -> List[CoverageTarget]:
    targets: list[CoverageTarget] = []
    for index, subsets in enumerate(context.s_subsets_by_j):
        for subset in subsets:
            targets.append(CoverageTarget(source_index=index, subset=subset))
    return targets
