from __future__ import annotations

from dataclasses import dataclass
import heapq
from itertools import combinations
from math import ceil, comb
import random
from time import perf_counter
from typing import List, Sequence

try:
    import numpy as np
except Exception:  # pragma: no cover - the solver still has a pure-Python fallback path.
    np = None

from app.coverage import (
    CoverageContext,
    build_context,
    calculate_additional_units,
    candidate_hit_indices,
    candidate_masks,
    candidate_sparse_hits,
    candidate_sparse_masks,
    is_sparse_effect,
    is_solution_complete,
    merge_state,
    uses_sparse_one_structure,
    uses_sparse_quota_structure,
)
from app.models import CompareResponseEntry, CoverageMode, SolveMetadata, SolveRequest, SolverProfile, VerificationReport
from app.verifier import verify_solution


@dataclass
class SolveResult:
    groups: List[List[int]]
    metadata: SolveMetadata
    verification: VerificationReport


@dataclass(frozen=True)
class ProfileConfig:
    candidate_limit: int
    sampled_candidate_target: int
    dense_one_candidate_limit: int | None
    one_full_top_window: int
    restarts: int
    choice_window: int
    exact_candidate_limit: int
    exact_group_limit: int
    repair_pair_search: bool
    covering_local_search_seconds: float
    covering_local_search_attempts: int
    covering_local_search_steps: int


def uses_bitset_mode(context: CoverageContext) -> bool:
    return (
        context.mode == CoverageMode.ONE
        and (context.s == context.j or uses_sparse_one_structure(context))
    ) or (
        context.s == context.j
        and (context.mode == CoverageMode.ALL or (context.mode == CoverageMode.AT_LEAST_T and context.quota == 1))
    )


def uses_sparse_quota_mode(context: CoverageContext) -> bool:
    return uses_sparse_quota_structure(context)


def uses_count_quota_mode(context: CoverageContext) -> bool:
    return False


def get_profile_config(profile: SolverProfile) -> ProfileConfig:
    if profile == SolverProfile.FAST:
        return ProfileConfig(
            candidate_limit=4000,
            sampled_candidate_target=1800,
            dense_one_candidate_limit=250000,
            one_full_top_window=64,
            restarts=1,
            choice_window=2,
            exact_candidate_limit=120,
            exact_group_limit=7,
            repair_pair_search=False,
            covering_local_search_seconds=0.0,
            covering_local_search_attempts=0,
            covering_local_search_steps=0,
        )
    if profile == SolverProfile.STRONG:
        return ProfileConfig(
            candidate_limit=80000,
            sampled_candidate_target=12000,
            dense_one_candidate_limit=None,
            one_full_top_window=1024,
            restarts=8,
            choice_window=6,
            exact_candidate_limit=260,
            exact_group_limit=12,
            repair_pair_search=True,
            covering_local_search_seconds=120.0,
            covering_local_search_attempts=12,
            covering_local_search_steps=120000,
        )
    return ProfileConfig(
        candidate_limit=25000,
        sampled_candidate_target=6000,
        dense_one_candidate_limit=None,
        one_full_top_window=128,
        restarts=4,
        choice_window=4,
        exact_candidate_limit=180,
        exact_group_limit=9,
        repair_pair_search=True,
        covering_local_search_seconds=50.0,
        covering_local_search_attempts=5,
        covering_local_search_steps=70000,
    )


def solve_request(request: SolveRequest) -> SolveResult:
    started_at = perf_counter()
    profile_config = get_profile_config(request.profile)

    full_one_result = solve_full_one_mode_if_eligible(request, profile_config, started_at)
    if full_one_result is not None:
        return full_one_result

    context = build_context(
        numbers=request.numbers,
        k=request.k,
        j=request.j,
        s=request.s,
        mode=request.mode,
        quota=request.quota,
        candidate_limit=profile_config.candidate_limit,
        sampled_candidate_target=profile_config.sampled_candidate_target,
        dense_one_candidate_limit=profile_config.dense_one_candidate_limit,
        force_full_candidates=request.force_full_candidates,
    )

    indexed_candidates = []
    target_to_candidates: list[list[int]] | None = None
    if uses_bitset_mode(context):
        target_to_candidates = [[] for _ in range(len(context.j_groups))]

    for candidate_index, group in enumerate(context.k_groups):
        hits: tuple[int, ...] | None = None
        if uses_bitset_mode(context):
            if context.s == context.j:
                hits = candidate_hit_indices(group, context)
            else:
                hits = candidate_sparse_hits(group, context)
            effect = 0
            for target_index in hits:
                effect |= 1 << target_index
                target_to_candidates[target_index].append(candidate_index)
        elif uses_sparse_quota_mode(context):
            effect = candidate_sparse_masks(group, context)
        else:
            effect = candidate_masks(group, context)
        indexed_candidates.append(
            {
                "group": group,
                "effect": effect,
                "signature": sum(group),
                "hits": hits,
            }
        )
    effect_by_group = {candidate["group"]: candidate["effect"] for candidate in indexed_candidates}

    lower_bound = estimate_lower_bound(indexed_candidates, context)
    greedy_groups, pruned_groups, repair_improvements = run_profiled_greedy(
        indexed_candidates=indexed_candidates,
        context=context,
        profile_config=profile_config,
        effect_by_group=effect_by_group,
        target_to_candidates=target_to_candidates,
    )
    exact_attempted = False
    exact_succeeded = False
    exact_eligible = (
        request.allow_exact
        and not context.sampled_candidates
        and len(indexed_candidates) <= profile_config.exact_candidate_limit
        and len(greedy_groups) <= profile_config.exact_group_limit
    )
    exact_skip_reason = ""
    chosen_groups = greedy_groups
    strategy = f"{request.profile.value.lower()}-greedy"

    local_search_improvements = 0
    local_search_result = optimize_covering_design_if_applicable(
        indexed_candidates=indexed_candidates,
        context=context,
        initial_groups=chosen_groups,
        lower_bound=lower_bound,
        profile_config=profile_config,
        started_at=started_at,
    )
    if local_search_result is not None and len(local_search_result) < len(chosen_groups):
        local_search_improvements = len(chosen_groups) - len(local_search_result)
        chosen_groups = local_search_result
        strategy = f"{request.profile.value.lower()}-covering-local-search"

    if exact_eligible:
        exact_attempted = True
        exact_groups = exact_search(indexed_candidates, context, upper_bound=len(greedy_groups))
        if exact_groups is not None:
            exact_succeeded = True
            chosen_groups = exact_groups
            strategy = f"{request.profile.value.lower()}-exact-search"
    else:
        exact_skip_reason = derive_exact_skip_reason(
            request,
            context,
            indexed_candidates,
            greedy_groups,
            profile_config,
        )

    groups = [list(group) for group in chosen_groups]
    runtime_ms = int((perf_counter() - started_at) * 1000)
    verification = verify_solution(request, groups)
    coverage_verified = verification.is_valid
    metadata = SolveMetadata(
        profile=request.profile,
        strategy=strategy,
        candidate_count=len(indexed_candidates),
        target_count=context.requirement_count,
        lower_bound=lower_bound,
        runtime_ms=runtime_ms,
        coverage_verified=coverage_verified,
        pruned_groups=pruned_groups,
        exact_eligible=exact_eligible,
        exact_attempted=exact_attempted,
        exact_succeeded=exact_succeeded,
        exact_skip_reason=exact_skip_reason,
        sampled_candidates=context.sampled_candidates,
        restart_count=profile_config.restarts,
        repair_improvements=repair_improvements + local_search_improvements,
    )
    if should_retry_with_full_candidates(request, context, metadata):
        return solve_request(request.model_copy(update={"force_full_candidates": True}))
    return SolveResult(groups=groups, metadata=metadata, verification=verification)


def should_retry_with_full_candidates(
    request: SolveRequest,
    context: CoverageContext,
    metadata: SolveMetadata,
) -> bool:
    if metadata.coverage_verified:
        return False
    if request.force_full_candidates:
        return False
    if not context.sampled_candidates:
        return False
    return comb(len(request.numbers), request.k) <= 220000


def optimize_covering_design_if_applicable(
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    initial_groups: Sequence[tuple[int, ...]],
    lower_bound: int,
    profile_config: ProfileConfig,
    started_at: float,
) -> list[tuple[int, ...]] | None:
    if profile_config.covering_local_search_seconds <= 0:
        return None
    if context.mode != CoverageMode.ONE or context.s != context.j:
        return None
    if context.sampled_candidates:
        return None
    if len(initial_groups) <= lower_bound:
        return None
    if len(indexed_candidates) > 30000 or len(context.j_groups) > 25000:
        return None

    candidate_covers: list[tuple[int, ...]] = []
    target_to_candidates: list[list[int]] = [[] for _ in range(len(context.j_groups))]
    group_to_candidate_index: dict[tuple[int, ...], int] = {}

    for candidate_index, candidate in enumerate(indexed_candidates):
        hits = candidate["hits"]
        if hits is None:
            return None
        cover = tuple(hits)
        candidate_covers.append(cover)
        group_to_candidate_index[candidate["group"]] = candidate_index
        for target_index in cover:
            target_to_candidates[target_index].append(candidate_index)

    initial_indices = [
        group_to_candidate_index[tuple(group)]
        for group in initial_groups
        if tuple(group) in group_to_candidate_index
    ]
    if len(initial_indices) != len(initial_groups):
        return None

    deadline = started_at + profile_config.covering_local_search_seconds
    target_sizes = build_covering_search_target_sizes(
        lower_bound=lower_bound,
        current_size=len(initial_indices),
    )
    best_indices = list(initial_indices)

    for target_size in target_sizes:
        if perf_counter() >= deadline:
            break
        found_indices = find_fixed_size_covering(
            candidate_covers=candidate_covers,
            target_to_candidates=target_to_candidates,
            target_count=len(context.j_groups),
            target_size=target_size,
            initial_indices=best_indices,
            attempts=profile_config.covering_local_search_attempts,
            max_steps=profile_config.covering_local_search_steps,
            deadline=deadline,
        )
        if found_indices is None:
            continue
        if len(found_indices) < len(best_indices):
            best_indices = found_indices
        if len(best_indices) <= lower_bound:
            break

    if len(best_indices) >= len(initial_indices):
        return None

    improved_groups = [indexed_candidates[candidate_index]["group"] for candidate_index in best_indices]
    if validate_solution(improved_groups, context):
        return improved_groups
    return None


def build_covering_search_target_sizes(lower_bound: int, current_size: int) -> list[int]:
    if lower_bound >= current_size:
        return []

    target_sizes = [lower_bound]
    near_current_start = max(lower_bound + 1, current_size - 12)
    target_sizes.extend(range(near_current_start, current_size))

    seen: set[int] = set()
    unique_sizes: list[int] = []
    for size in target_sizes:
        if lower_bound <= size < current_size and size not in seen:
            seen.add(size)
            unique_sizes.append(size)
    return unique_sizes


def find_fixed_size_covering(
    candidate_covers: Sequence[tuple[int, ...]],
    target_to_candidates: Sequence[Sequence[int]],
    target_count: int,
    target_size: int,
    initial_indices: Sequence[int],
    attempts: int,
    max_steps: int,
    deadline: float,
) -> list[int] | None:
    seeds = [1, 0, 7, 13, 29, 43, 71, 97, 131, 173, 211, 257]
    for attempt_index in range(attempts):
        if perf_counter() >= deadline:
            return None
        rng = random.Random(seeds[attempt_index % len(seeds)] + attempt_index * 1009 + target_size * 17)
        selected = initialize_fixed_covering_selection(
            candidate_covers=candidate_covers,
            target_count=target_count,
            target_size=target_size,
            initial_indices=initial_indices,
            rng=rng,
            use_trimmed_initial=(attempt_index % 2 == 0),
        )
        found = repair_fixed_size_covering(
            candidate_covers=candidate_covers,
            target_to_candidates=target_to_candidates,
            target_count=target_count,
            selected=selected,
            rng=rng,
            max_steps=max_steps,
            deadline=deadline,
        )
        if found is not None:
            return found
    return None


def initialize_fixed_covering_selection(
    candidate_covers: Sequence[tuple[int, ...]],
    target_count: int,
    target_size: int,
    initial_indices: Sequence[int],
    rng: random.Random,
    use_trimmed_initial: bool,
) -> set[int]:
    if use_trimmed_initial and len(initial_indices) >= target_size:
        selected = set(initial_indices)
        cover_counts = [0] * target_count
        for candidate_index in selected:
            for target_index in candidate_covers[candidate_index]:
                cover_counts[target_index] += 1

        while len(selected) > target_size:
            best_loss = None
            removal_options: list[int] = []
            for candidate_index in selected:
                loss = sum(1 for target_index in candidate_covers[candidate_index] if cover_counts[target_index] == 1)
                if best_loss is None or loss < best_loss:
                    best_loss = loss
                    removal_options = [candidate_index]
                elif loss == best_loss:
                    removal_options.append(candidate_index)
            removed = rng.choice(removal_options)
            selected.remove(removed)
            for target_index in candidate_covers[removed]:
                cover_counts[target_index] -= 1
        return selected

    return set(rng.sample(range(len(candidate_covers)), target_size))


def repair_fixed_size_covering(
    candidate_covers: Sequence[tuple[int, ...]],
    target_to_candidates: Sequence[Sequence[int]],
    target_count: int,
    selected: set[int],
    rng: random.Random,
    max_steps: int,
    deadline: float,
) -> list[int] | None:
    cover_counts = [0] * target_count
    for candidate_index in selected:
        for target_index in candidate_covers[candidate_index]:
            cover_counts[target_index] += 1

    uncovered = {target_index for target_index, count in enumerate(cover_counts) if count == 0}
    if not uncovered:
        return sorted(selected)

    for step in range(max_steps):
        if not uncovered:
            return sorted(selected)
        if step % 256 == 0 and perf_counter() >= deadline:
            return None

        focus_target = rng.choice(tuple(uncovered))
        add_options = [candidate_index for candidate_index in target_to_candidates[focus_target] if candidate_index not in selected]
        if not add_options:
            continue

        removal_losses = sorted(
            (
                sum(1 for target_index in candidate_covers[candidate_index] if cover_counts[target_index] == 1),
                candidate_index,
            )
            for candidate_index in selected
        )

        best_score = None
        best_moves: list[tuple[int, int]] = []

        for add_index in add_options:
            add_cover = candidate_covers[add_index]
            add_cover_set = set(add_cover)
            gain = sum(1 for target_index in add_cover if cover_counts[target_index] == 0)
            if gain <= 0:
                continue

            for base_loss, remove_index in removal_losses:
                if best_score is not None and base_loss - len(add_cover) > best_score + gain:
                    break

                saved_overlap = sum(
                    1
                    for target_index in candidate_covers[remove_index]
                    if cover_counts[target_index] == 1 and target_index in add_cover_set
                )
                loss = base_loss - saved_overlap
                score = loss - gain
                if best_score is None or score < best_score:
                    best_score = score
                    best_moves = [(add_index, remove_index)]
                elif score == best_score:
                    best_moves.append((add_index, remove_index))

        if not best_moves:
            continue

        if rng.random() < 0.02:
            add_index = rng.choice(add_options)
            remove_index = rng.choice(tuple(selected))
            if add_index == remove_index:
                continue
        else:
            add_index, remove_index = rng.choice(best_moves)

        selected.add(add_index)
        for target_index in candidate_covers[add_index]:
            if cover_counts[target_index] == 0:
                uncovered.discard(target_index)
            cover_counts[target_index] += 1

        selected.remove(remove_index)
        for target_index in candidate_covers[remove_index]:
            cover_counts[target_index] -= 1
            if cover_counts[target_index] == 0:
                uncovered.add(target_index)

    return sorted(selected) if not uncovered else None


def solve_full_one_mode_if_eligible(
    request: SolveRequest,
    profile_config: ProfileConfig,
    started_at: float,
) -> SolveResult | None:
    if np is None:
        return None
    if request.mode != CoverageMode.ONE:
        return None
    if request.s >= request.j:
        return None
    if request.j == request.s + 1:
        return None

    n_value = len(request.numbers)
    candidate_count = comb(n_value, request.k)
    target_count = comb(n_value, request.j)
    target_memberships = target_count * comb(request.j, request.s)
    candidate_memberships = candidate_count * comb(request.k, request.s)

    # This path is intentionally bounded: it is designed for PDF-sized full
    # candidate pools such as C(25, 6)=177100 without exhausting memory.
    if candidate_count > 220000:
        return None
    if target_count > 250000:
        return None
    if target_memberships > 5_000_000 or candidate_memberships > 5_000_000:
        return None

    return solve_full_one_mode(request, profile_config, started_at)


def solve_full_one_mode(
    request: SolveRequest,
    profile_config: ProfileConfig,
    started_at: float,
) -> SolveResult:
    numbers = tuple(sorted(request.numbers))
    s_combos = list(combinations(numbers, request.s))
    s_index = {combo: index for index, combo in enumerate(s_combos)}
    target_groups = list(combinations(numbers, request.j))
    target_subset_count = comb(request.j, request.s)
    candidate_subset_count = comb(request.k, request.s)

    s_to_targets: list[list[int]] = [[] for _ in s_combos]
    target_s_indices: list[tuple[int, ...]] = []
    for target_index, target_group in enumerate(target_groups):
        subset_indices = tuple(s_index[subset] for subset in combinations(target_group, request.s))
        target_s_indices.append(subset_indices)
        for subset_index in subset_indices:
            s_to_targets[subset_index].append(target_index)

    candidate_groups = list(combinations(numbers, request.k))
    matrix_dtype = np.uint16 if len(s_combos) <= 65535 else np.uint32
    candidate_s_matrix = np.empty((len(candidate_groups), candidate_subset_count), dtype=matrix_dtype)
    for candidate_index, candidate_group in enumerate(candidate_groups):
        candidate_s_matrix[candidate_index, :] = [
            s_index[subset] for subset in combinations(candidate_group, request.s)
        ]

    uncovered = np.ones(len(target_groups), dtype=np.bool_)
    uncovered_remaining = len(target_groups)
    uncovered_count_by_s = np.array([len(targets) for targets in s_to_targets], dtype=np.int32)
    selected_candidates = np.zeros(len(candidate_groups), dtype=np.bool_)
    seen_targets = np.zeros(len(target_groups), dtype=np.int32)
    seen_stamp = 0
    chosen_indices: list[int] = []
    top_window = min(profile_config.one_full_top_window, len(candidate_groups))

    while uncovered_remaining > 0:
        scores = uncovered_count_by_s[candidate_s_matrix].sum(axis=1)
        scores[selected_candidates] = -1
        if top_window < len(scores):
            top_indices = np.argpartition(scores, -top_window)[-top_window:]
        else:
            top_indices = np.arange(len(scores))
        top_indices = top_indices[np.argsort(scores[top_indices])[::-1]]

        best_gain = -1
        best_candidate_index: int | None = None
        best_covered_targets: list[int] = []

        for raw_candidate_index in top_indices:
            candidate_index = int(raw_candidate_index)
            if scores[candidate_index] <= 0:
                break

            seen_stamp += 1
            gain = 0
            covered_targets: list[int] = []
            for subset_index in candidate_s_matrix[candidate_index]:
                for target_index in s_to_targets[int(subset_index)]:
                    if uncovered[target_index] and seen_targets[target_index] != seen_stamp:
                        seen_targets[target_index] = seen_stamp
                        gain += 1
                        covered_targets.append(target_index)

            if gain > best_gain:
                best_gain = gain
                best_candidate_index = candidate_index
                best_covered_targets = covered_targets

        if best_candidate_index is None or best_gain <= 0:
            break

        selected_candidates[best_candidate_index] = True
        chosen_indices.append(best_candidate_index)

        for target_index in best_covered_targets:
            if not uncovered[target_index]:
                continue
            uncovered[target_index] = False
            uncovered_remaining -= 1
            for subset_index in target_s_indices[target_index]:
                uncovered_count_by_s[subset_index] -= 1

    before_prune = len(chosen_indices)
    chosen_indices = prune_full_one_indices(
        chosen_indices=chosen_indices,
        candidate_s_matrix=candidate_s_matrix,
        s_to_targets=s_to_targets,
        target_count=len(target_groups),
    )
    groups = [list(candidate_groups[index]) for index in chosen_indices]
    verification = verify_solution(request, groups)
    runtime_ms = int((perf_counter() - started_at) * 1000)
    max_cover = max_one_candidate_cover_count(
        n=len(numbers),
        k=request.k,
        j=request.j,
        s=request.s,
    )
    lower_bound = ceil(len(target_groups) / max_cover) if max_cover else 0
    metadata = SolveMetadata(
        profile=request.profile,
        strategy=f"{request.profile.value.lower()}-full-one-vector-greedy",
        candidate_count=len(candidate_groups),
        target_count=len(target_groups),
        lower_bound=lower_bound,
        runtime_ms=runtime_ms,
        coverage_verified=verification.is_valid,
        pruned_groups=before_prune - len(chosen_indices),
        exact_eligible=False,
        exact_attempted=False,
        exact_succeeded=False,
        exact_skip_reason="Full-candidate optimized greedy path; exact set-cover search is not attempted.",
        sampled_candidates=False,
        restart_count=1,
        repair_improvements=0,
    )
    return SolveResult(groups=groups, metadata=metadata, verification=verification)


def prune_full_one_indices(
    chosen_indices: Sequence[int],
    candidate_s_matrix: object,
    s_to_targets: Sequence[Sequence[int]],
    target_count: int,
) -> list[int]:
    cover_counts = np.zeros(target_count, dtype=np.uint16)
    seen_targets = np.zeros(target_count, dtype=np.int32)
    seen_stamp = 0
    cover_lists: list[list[int]] = []

    for candidate_index in chosen_indices:
        seen_stamp += 1
        covered_targets: list[int] = []
        for subset_index in candidate_s_matrix[candidate_index]:
            for target_index in s_to_targets[int(subset_index)]:
                if seen_targets[target_index] == seen_stamp:
                    continue
                seen_targets[target_index] = seen_stamp
                covered_targets.append(target_index)
                cover_counts[target_index] += 1
        cover_lists.append(covered_targets)

    keep_flags = [True] * len(chosen_indices)
    changed = True
    while changed:
        changed = False
        for index, covered_targets in enumerate(cover_lists):
            if not keep_flags[index]:
                continue
            if all(cover_counts[target_index] > 1 for target_index in covered_targets):
                keep_flags[index] = False
                changed = True
                for target_index in covered_targets:
                    cover_counts[target_index] -= 1

    return [candidate_index for candidate_index, keep in zip(chosen_indices, keep_flags) if keep]


def max_one_candidate_cover_count(n: int, k: int, j: int, s: int) -> int:
    return sum(comb(k, overlap) * comb(n - k, j - overlap) for overlap in range(s, min(k, j) + 1))


def compare_profiles(request: SolveRequest) -> list[CompareResponseEntry]:
    results: list[CompareResponseEntry] = []
    for profile in (SolverProfile.FAST, SolverProfile.BALANCED, SolverProfile.STRONG):
        profile_request = request.model_copy(update={"profile": profile})
        solved = solve_request(profile_request)
        results.append(
            CompareResponseEntry(
                profile=profile,
                result_count=len(solved.groups),
                metadata=solved.metadata,
            )
        )
    results.sort(key=lambda entry: (entry.result_count, entry.metadata.runtime_ms, entry.metadata.candidate_count))
    return results


def run_profiled_greedy(
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    profile_config: ProfileConfig,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int],
    target_to_candidates: list[list[int]] | None = None,
) -> tuple[List[tuple[int, ...]], int, int]:
    best_groups: list[tuple[int, ...]] | None = None
    best_pruned = 0
    best_repairs = 0
    for restart_index in range(profile_config.restarts):
        candidate_groups, pruned_groups = greedy_cover(
            indexed_candidates=indexed_candidates,
            context=context,
            restart_index=restart_index,
            choice_window=profile_config.choice_window,
            effect_by_group=effect_by_group,
            target_to_candidates=target_to_candidates,
        )
        improved_groups, repair_improvements = improve_solution(
            candidate_groups,
            indexed_candidates,
            context,
            enable_pair_search=profile_config.repair_pair_search,
            effect_by_group=effect_by_group,
        )
        if best_groups is None or is_better_solution(improved_groups, best_groups):
            best_groups = improved_groups
            best_pruned = pruned_groups
            best_repairs = repair_improvements
    return best_groups or [], best_pruned, best_repairs


def greedy_cover(
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    restart_index: int = 0,
    choice_window: int = 1,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
    target_to_candidates: list[list[int]] | None = None,
) -> tuple[List[tuple[int, ...]], int]:
    if uses_bitset_mode(context):
        return greedy_cover_one_mode(
            indexed_candidates=indexed_candidates,
            context=context,
            restart_index=restart_index,
            choice_window=choice_window,
            effect_by_group=effect_by_group,
            target_to_candidates=target_to_candidates,
        )
    if uses_sparse_quota_mode(context):
        return greedy_cover_sparse_quota_mode(
            indexed_candidates=indexed_candidates,
            context=context,
            restart_index=restart_index,
            choice_window=choice_window,
            effect_by_group=effect_by_group,
        )
    if uses_count_quota_mode(context):
        return greedy_cover_count_quota_mode(
            indexed_candidates=indexed_candidates,
            context=context,
            restart_index=restart_index,
            choice_window=choice_window,
            effect_by_group=effect_by_group,
        )

    chosen: list[tuple[int, ...]] = []
    current_state: list[int] | int = 0 if uses_bitset_mode(context) else [0] * len(context.j_groups)
    remaining = list(indexed_candidates)
    step = 0

    while not is_solution_complete(current_state, context):
        ranked_candidates: list[tuple[int, int, int]] = []
        for index, candidate in enumerate(remaining):
            gain = calculate_additional_units(current_state, candidate["effect"], context)
            if gain > 0:
                ranked_candidates.append((gain, candidate["signature"], index))
        if not ranked_candidates:
            break
        ranked_candidates.sort(reverse=True)
        window = min(choice_window, len(ranked_candidates))
        selected_rank = (restart_index + step) % window
        _, _, selected_index = ranked_candidates[selected_rank]
        selected = remaining.pop(selected_index)
        chosen.append(selected["group"])
        current_state = merge_state(current_state, selected["effect"], context)
        step += 1

    before_prune = len(chosen)
    chosen = prune_redundant(chosen, context, effect_by_group=effect_by_group)
    return chosen, before_prune - len(chosen)


def greedy_cover_one_mode(
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    restart_index: int,
    choice_window: int,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
    target_to_candidates: list[list[int]] | None = None,
) -> tuple[List[tuple[int, ...]], int]:
    chosen: list[tuple[int, ...]] = []
    current_state = 0
    step = 0
    candidate_count = len(indexed_candidates)
    gains = [len(candidate["hits"]) for candidate in indexed_candidates]
    selected_flags = [False] * candidate_count
    versions = [0] * candidate_count
    heap: list[tuple[int, int, int, int]] = [
        (-gains[index], -candidate["signature"], index, 0)
        for index, candidate in enumerate(indexed_candidates)
    ]
    heapq.heapify(heap)
    target_to_candidates = target_to_candidates or []

    while current_state != context.full_cover_mask:
        window_candidates: list[tuple[int, int]] = []
        popped_entries: list[tuple[int, int, int, int]] = []
        while heap and len(window_candidates) < choice_window:
            neg_gain, neg_signature, candidate_index, version = heapq.heappop(heap)
            if selected_flags[candidate_index] or version != versions[candidate_index]:
                continue
            if gains[candidate_index] <= 0:
                continue
            popped_entries.append((neg_gain, neg_signature, candidate_index, version))
            window_candidates.append((candidate_index, -neg_signature))
        if not window_candidates:
            break

        selected_rank = (restart_index + step) % len(window_candidates)
        selected_index = window_candidates[selected_rank][0]
        selected_flags[selected_index] = True
        selected = indexed_candidates[selected_index]
        chosen.append(selected["group"])

        for _, _, candidate_index, version in popped_entries:
            if candidate_index != selected_index and not selected_flags[candidate_index] and version == versions[candidate_index]:
                heapq.heappush(heap, (-gains[candidate_index], -indexed_candidates[candidate_index]["signature"], candidate_index, version))

        for target_index in selected["hits"]:
            target_bit = 1 << target_index
            if current_state & target_bit:
                continue
            current_state |= target_bit
            for candidate_index in target_to_candidates[target_index]:
                if selected_flags[candidate_index] or gains[candidate_index] <= 0:
                    continue
                gains[candidate_index] -= 1
                versions[candidate_index] += 1
                if gains[candidate_index] > 0:
                    heapq.heappush(
                        heap,
                        (-gains[candidate_index], -indexed_candidates[candidate_index]["signature"], candidate_index, versions[candidate_index]),
                    )
        step += 1

    before_prune = len(chosen)
    chosen = prune_redundant(chosen, context, effect_by_group=effect_by_group)
    return chosen, before_prune - len(chosen)


def greedy_cover_sparse_quota_mode(
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    restart_index: int,
    choice_window: int,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
) -> tuple[List[tuple[int, ...]], int]:
    incremental_result = greedy_cover_sparse_quota_mode_incremental(
        indexed_candidates=indexed_candidates,
        context=context,
        restart_index=restart_index,
        choice_window=choice_window,
        effect_by_group=effect_by_group,
    )
    if incremental_result is not None:
        return incremental_result

    chosen: list[tuple[int, ...]] = []
    current_state: list[int] = [0] * len(context.j_groups)
    current_units = 0
    remaining = list(indexed_candidates)
    step = 0
    quota = context.quota

    while current_units < context.requirement_count:
        top_candidates: list[tuple[int, int, int]] = []
        for index, candidate in enumerate(remaining):
            gain = 0
            for target_index, mask in candidate["effect"]:
                old_mask = current_state[target_index]
                gain += min(quota, (old_mask | mask).bit_count()) - min(quota, old_mask.bit_count())
            if gain <= 0:
                continue
            item = (gain, candidate["signature"], index)
            if len(top_candidates) < choice_window:
                heapq.heappush(top_candidates, item)
            elif item > top_candidates[0]:
                heapq.heapreplace(top_candidates, item)
        if not top_candidates:
            break
        ranked_candidates = sorted(top_candidates, reverse=True)
        selected_rank = (restart_index + step) % len(ranked_candidates)
        _, _, selected_index = ranked_candidates[selected_rank]
        selected = remaining.pop(selected_index)
        chosen.append(selected["group"])
        for target_index, mask in selected["effect"]:
            old_mask = current_state[target_index]
            new_mask = old_mask | mask
            current_units += min(quota, new_mask.bit_count()) - min(quota, old_mask.bit_count())
            current_state[target_index] = new_mask
        step += 1

    before_prune = len(chosen)
    chosen = prune_redundant(chosen, context, effect_by_group=effect_by_group)
    return chosen, before_prune - len(chosen)


def greedy_cover_sparse_quota_mode_incremental(
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    restart_index: int,
    choice_window: int,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
) -> tuple[List[tuple[int, ...]], int] | None:
    effect_count = sum(len(candidate["effect"]) for candidate in indexed_candidates)
    if effect_count > 5_000_000:
        return None

    target_to_entries: list[list[int]] = [[] for _ in range(len(context.j_groups))]
    gains = [0] * len(indexed_candidates)
    for candidate_index, candidate in enumerate(indexed_candidates):
        candidate_gain = 0
        for target_index, mask in candidate["effect"]:
            candidate_gain += min(context.quota, mask.bit_count())
            # Encode the candidate index and the candidate's target mask in one
            # integer to avoid millions of tiny tuple allocations.
            target_to_entries[target_index].append((candidate_index << 8) | mask)
        gains[candidate_index] = candidate_gain

    chosen: list[tuple[int, ...]] = []
    current_state = [0] * len(context.j_groups)
    current_units = 0
    selected_flags = [False] * len(indexed_candidates)
    versions = [0] * len(indexed_candidates)
    touched_marks = [0] * len(indexed_candidates)
    touched_stamp = 0
    mask_bit_counts = [mask.bit_count() for mask in range(1 << context.j)]
    quota = context.quota
    heap: list[tuple[int, int, int, int, int]] = [
        (-gain, -candidate["signature"], -candidate_index, candidate_index, 0)
        for candidate_index, (gain, candidate) in enumerate(zip(gains, indexed_candidates))
        if gain > 0
    ]
    heapq.heapify(heap)
    step = 0

    while current_units < context.requirement_count:
        window_entries: list[tuple[int, int, int, int, int]] = []
        while heap and len(window_entries) < choice_window:
            neg_gain, neg_signature, neg_candidate_index, candidate_index, version = heapq.heappop(heap)
            if selected_flags[candidate_index] or version != versions[candidate_index]:
                continue
            if gains[candidate_index] <= 0:
                continue
            window_entries.append((neg_gain, neg_signature, neg_candidate_index, candidate_index, version))

        if not window_entries:
            break

        ranked_entries = sorted(window_entries)
        selected_rank = (restart_index + step) % len(ranked_entries)
        _, _, _, selected_index, selected_version = ranked_entries[selected_rank]
        selected_flags[selected_index] = True
        selected = indexed_candidates[selected_index]
        chosen.append(selected["group"])

        for neg_gain, neg_signature, neg_candidate_index, candidate_index, version in window_entries:
            if candidate_index != selected_index and not selected_flags[candidate_index] and version == versions[candidate_index]:
                heapq.heappush(heap, (neg_gain, neg_signature, neg_candidate_index, candidate_index, version))

        touched_stamp += 1
        touched_candidates: list[int] = []
        for target_index, selected_mask in selected["effect"]:
            old_target_mask = current_state[target_index]
            new_target_mask = old_target_mask | selected_mask
            if new_target_mask == old_target_mask:
                continue

            old_target_units = min(quota, mask_bit_counts[old_target_mask])
            new_target_units = min(quota, mask_bit_counts[new_target_mask])
            current_units += new_target_units - old_target_units
            current_state[target_index] = new_target_mask

            for encoded_entry in target_to_entries[target_index]:
                candidate_index = encoded_entry >> 8
                if selected_flags[candidate_index]:
                    continue
                candidate_mask = encoded_entry & 0xFF
                old_contribution = min(quota, mask_bit_counts[old_target_mask | candidate_mask]) - old_target_units
                new_contribution = min(quota, mask_bit_counts[new_target_mask | candidate_mask]) - new_target_units
                if old_contribution == new_contribution:
                    continue
                gains[candidate_index] += new_contribution - old_contribution
                if touched_marks[candidate_index] != touched_stamp:
                    touched_marks[candidate_index] = touched_stamp
                    touched_candidates.append(candidate_index)

        for candidate_index in touched_candidates:
            versions[candidate_index] += 1
            if gains[candidate_index] > 0:
                heapq.heappush(
                    heap,
                    (
                        -gains[candidate_index],
                        -indexed_candidates[candidate_index]["signature"],
                        -candidate_index,
                        candidate_index,
                        versions[candidate_index],
                    ),
                )

        versions[selected_index] = selected_version + 1
        step += 1

    before_prune = len(chosen)
    chosen = prune_redundant(chosen, context, effect_by_group=effect_by_group)
    return chosen, before_prune - len(chosen)


def greedy_cover_count_quota_mode(
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    restart_index: int,
    choice_window: int,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
) -> tuple[List[tuple[int, ...]], int]:
    chosen: list[tuple[int, ...]] = []
    current_state: list[int] = [0] * len(context.j_groups)
    remaining = list(indexed_candidates)
    step = 0
    quota = context.quota

    while not is_solution_complete(current_state, context):
        top_candidates: list[tuple[int, int, int]] = []
        for index, candidate in enumerate(remaining):
            gain = 0
            effect = candidate["effect"]
            for target_index, hit_count in enumerate(effect):
                if hit_count <= 0:
                    continue
                old_value = current_state[target_index]
                if old_value >= quota:
                    continue
                spare = quota - old_value
                gain += hit_count if hit_count < spare else spare
            if gain <= 0:
                continue
            item = (gain, candidate["signature"], index)
            if len(top_candidates) < choice_window:
                heapq.heappush(top_candidates, item)
            elif item > top_candidates[0]:
                heapq.heapreplace(top_candidates, item)
        if not top_candidates:
            break
        ranked_candidates = sorted(top_candidates, reverse=True)
        selected_rank = (restart_index + step) % len(ranked_candidates)
        _, _, selected_index = ranked_candidates[selected_rank]
        selected = remaining.pop(selected_index)
        chosen.append(selected["group"])
        for target_index, hit_count in enumerate(selected["effect"]):
            if hit_count > 0:
                current_state[target_index] += hit_count
        step += 1

    before_prune = len(chosen)
    chosen = prune_redundant(chosen, context, effect_by_group=effect_by_group)
    return chosen, before_prune - len(chosen)


def prune_redundant(
    chosen: Sequence[tuple[int, ...]],
    context: CoverageContext,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
) -> List[tuple[int, ...]]:
    if uses_bitset_mode(context):
        return prune_redundant_bitset_mode(chosen, context, effect_by_group=effect_by_group)
    if uses_sparse_quota_mode(context):
        return prune_redundant_sparse_quota_mode(chosen, context, effect_by_group=effect_by_group)

    current = list(chosen)
    index = 0
    while index < len(current):
        trial = current[:index] + current[index + 1 :]
        if validate_solution(trial, context, effect_by_group=effect_by_group):
            current = trial
            continue
        index += 1
    return current


def prune_redundant_sparse_quota_mode(
    chosen: Sequence[tuple[int, ...]],
    context: CoverageContext,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
) -> List[tuple[int, ...]]:
    current = list(chosen)
    subset_count = context.j
    cover_counts: dict[int, list[int]] = {}
    group_effects: list[tuple[tuple[int, int], ...]] = []

    for group in current:
        key = tuple(group)
        effect = effect_by_group[key] if effect_by_group is not None and key in effect_by_group else candidate_sparse_masks(group, context)
        assert is_sparse_effect(effect)
        group_effect = tuple(effect)
        group_effects.append(group_effect)
        for target_index, mask in group_effect:
            counts = cover_counts.setdefault(target_index, [0] * subset_count)
            bitset = mask
            while bitset:
                bit = bitset & -bitset
                counts[bit.bit_length() - 1] += 1
                bitset ^= bit

    index = 0
    while index < len(current):
        group_effect = group_effects[index]
        removable = True
        for target_index, mask in group_effect:
            counts = cover_counts[target_index]
            covered_after = 0
            for bit_index, count in enumerate(counts):
                remaining = count - (1 if (mask >> bit_index) & 1 else 0)
                if remaining > 0:
                    covered_after += 1
            if covered_after < context.quota:
                removable = False
                break
        if removable:
            for target_index, mask in group_effect:
                counts = cover_counts[target_index]
                bitset = mask
                while bitset:
                    bit = bitset & -bitset
                    counts[bit.bit_length() - 1] -= 1
                    bitset ^= bit
            current.pop(index)
            group_effects.pop(index)
            continue
        index += 1
    return current


def prune_redundant_bitset_mode(
    chosen: Sequence[tuple[int, ...]],
    context: CoverageContext,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
) -> List[tuple[int, ...]]:
    current = list(chosen)
    cover_counts = [0] * len(context.j_groups)
    group_masks: list[int] = []

    for group in current:
        key = tuple(group)
        if effect_by_group is not None and key in effect_by_group:
            mask = effect_by_group[key]
        elif context.mode == CoverageMode.ONE and context.s < context.j:
            mask = 0
            for target_index in candidate_sparse_hits(group, context):
                mask |= 1 << target_index
        else:
            mask = candidate_masks(group, context)
        assert isinstance(mask, int)
        group_masks.append(mask)
        bitset = mask
        while bitset:
            bit = bitset & -bitset
            cover_counts[bit.bit_length() - 1] += 1
            bitset ^= bit

    index = 0
    while index < len(current):
        mask = group_masks[index]
        removable = True
        bitset = mask
        touched: list[int] = []
        while bitset:
            bit = bitset & -bitset
            target_index = bit.bit_length() - 1
            touched.append(target_index)
            if cover_counts[target_index] <= 1:
                removable = False
                break
            bitset ^= bit
        if removable:
            for target_index in touched:
                cover_counts[target_index] -= 1
            current.pop(index)
            group_masks.pop(index)
            continue
        index += 1
    return current


def validate_solution(
    groups: Sequence[Sequence[int]],
    context: CoverageContext,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int] | None = None,
) -> bool:
    if uses_sparse_quota_mode(context):
        state = [0] * len(context.j_groups)
        for group in groups:
            key = tuple(group)
            effect = effect_by_group[key] if effect_by_group is not None and key in effect_by_group else candidate_sparse_masks(group, context)
            assert is_sparse_effect(effect)
            for target_index, mask in effect:
                state[target_index] |= mask
        return is_solution_complete(state, context)

    state: list[int] | int = 0 if uses_bitset_mode(context) else [0] * len(context.j_groups)
    for group in groups:
        key = tuple(group)
        if effect_by_group is not None and key in effect_by_group:
            effect = effect_by_group[key]
        elif context.mode == CoverageMode.ONE and context.s < context.j and uses_bitset_mode(context):
            effect = 0
            for target_index in candidate_sparse_hits(group, context):
                effect |= 1 << target_index
        else:
            effect = candidate_masks(group, context)
        state = merge_state(state, effect, context)
    return is_solution_complete(state, context)


def improve_solution(
    chosen_groups: Sequence[tuple[int, ...]],
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    enable_pair_search: bool,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int],
) -> tuple[List[tuple[int, ...]], int]:
    current = list(chosen_groups)
    improvements = 0
    if not enable_pair_search or len(current) < 4:
        return current, improvements

    # Pair-repair gives better results on small instances, but its cost grows
    # quickly with both the candidate pool and the current cover size.
    if len(current) * len(indexed_candidates) > 8000:
        current = prune_redundant(current, context, effect_by_group=effect_by_group)
        return current, improvements

    improved = True
    while improved:
        improved = False
        for left in range(len(current)):
            if improved:
                break
            for right in range(left + 1, len(current)):
                base = [group for index, group in enumerate(current) if index not in {left, right}]
                repaired = rebuild_with_budget(
                    base_groups=base,
                    indexed_candidates=indexed_candidates,
                    context=context,
                    max_total_size=len(current) - 1,
                    effect_by_group=effect_by_group,
                )
                if repaired is not None and len(repaired) < len(current):
                    current = repaired
                    improvements += 1
                    improved = True
                    break
    current = prune_redundant(current, context, effect_by_group=effect_by_group)
    return current, improvements


def rebuild_with_budget(
    base_groups: Sequence[tuple[int, ...]],
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    max_total_size: int,
    effect_by_group: dict[tuple[int, ...], Sequence[int] | int],
) -> List[tuple[int, ...]] | None:
    current = list(base_groups)
    current_state: list[int] | int = 0 if uses_bitset_mode(context) else [0] * len(context.j_groups)
    selected_keys = {tuple(group) for group in current}
    for group in current:
        current_state = merge_state(current_state, effect_by_group[tuple(group)], context)
    if is_solution_complete(current_state, context):
        return current

    remaining = [candidate for candidate in indexed_candidates if candidate["group"] not in selected_keys]
    while not is_solution_complete(current_state, context) and len(current) < max_total_size:
        best_choice = None
        best_gain = 0
        for candidate in remaining:
            gain = calculate_additional_units(current_state, candidate["effect"], context)
            if gain > best_gain:
                best_gain = gain
                best_choice = candidate
        if best_choice is None or best_gain <= 0:
            return None
        current.append(best_choice["group"])
        current_state = merge_state(current_state, best_choice["effect"], context)
        remaining = [candidate for candidate in remaining if candidate["group"] != best_choice["group"]]
    if not is_solution_complete(current_state, context):
        return None
    return prune_redundant(current, context, effect_by_group=effect_by_group)


def is_better_solution(candidate: Sequence[tuple[int, ...]], best: Sequence[tuple[int, ...]]) -> bool:
    if len(candidate) != len(best):
        return len(candidate) < len(best)
    candidate_sum = sum(sum(group) for group in candidate)
    best_sum = sum(sum(group) for group in best)
    return candidate_sum < best_sum


def estimate_lower_bound(indexed_candidates: Sequence[dict], context: CoverageContext) -> int:
    if not indexed_candidates:
        return 0
    empty_state: list[int] | int = 0 if uses_bitset_mode(context) else [0] * len(context.j_groups)
    max_gain = max(
        calculate_additional_units(empty_state, candidate["effect"], context)
        for candidate in indexed_candidates
    )
    if max_gain <= 0:
        return 0
    lower_bound = ceil(context.requirement_count / max_gain)
    if context.mode == CoverageMode.ONE and context.s == context.j:
        lower_bound = max(lower_bound, schonheim_lower_bound(len(context.numbers), context.k, context.j))
    return lower_bound


def schonheim_lower_bound(n: int, k: int, t: int) -> int:
    lower_bound = 1
    for index in range(t - 1, -1, -1):
        lower_bound = ceil((n - index) * lower_bound / (k - index))
    return lower_bound


def derive_exact_skip_reason(
    request: SolveRequest,
    context: CoverageContext,
    indexed_candidates: Sequence[dict],
    greedy_groups: Sequence[tuple[int, ...]],
    profile_config: ProfileConfig,
) -> str:
    if not request.allow_exact:
        return "Exact search disabled by request."
    if context.sampled_candidates:
        return "Candidate sampling is active for this instance size."
    if len(indexed_candidates) > profile_config.exact_candidate_limit:
        return "Too many candidate groups for the exact-search limit."
    if len(greedy_groups) > profile_config.exact_group_limit:
        return "Greedy upper bound is too large for the current exact-search depth limit."
    return ""


def exact_search(
    indexed_candidates: Sequence[dict],
    context: CoverageContext,
    upper_bound: int,
) -> List[tuple[int, ...]] | None:
    empty_state: list[int] | int = 0 if uses_bitset_mode(context) else [0] * len(context.j_groups)
    scored_candidates = sorted(
        indexed_candidates,
        key=lambda candidate: calculate_additional_units(empty_state, candidate["effect"], context),
        reverse=True,
    )
    for limit in range(1, upper_bound):
        solution = bounded_depth_search(
            scored_candidates,
            context,
            start_index=0,
            limit=limit,
            current_state=empty_state,
            current_groups=[],
        )
        if solution is not None:
            return solution
    return None


def bounded_depth_search(
    candidates: Sequence[dict],
    context: CoverageContext,
    start_index: int,
    limit: int,
    current_state: List[int] | int,
    current_groups: List[tuple[int, ...]],
) -> List[tuple[int, ...]] | None:
    if is_solution_complete(current_state, context):
        return list(current_groups)
    if len(current_groups) >= limit:
        return None

    max_gain = 0
    total_deficit = 0
    if uses_bitset_mode(context) and isinstance(current_state, int):
        total_deficit = len(context.j_groups) - current_state.bit_count()
    else:
        for index, state_value in enumerate(current_state):
            if context.mode == CoverageMode.ONE:
                total_deficit += 0 if state_value > 0 else 1
            elif context.mode == CoverageMode.AT_LEAST_T:
                total_deficit += max(context.quota - state_value.bit_count(), 0)
            else:
                covered = state_value.bit_count()
                required = len(context.s_subsets_by_j[index])
                total_deficit += max(required - covered, 0)
    for candidate in candidates[start_index:]:
        gain = calculate_additional_units(current_state, candidate["effect"], context)
        if gain > max_gain:
            max_gain = gain
    if max_gain == 0:
        return None
    lower_bound = ceil(total_deficit / max_gain)
    if len(current_groups) + lower_bound > limit:
        return None

    focus_index = choose_focus_target(current_state, context)
    options = []
    for candidate_index in range(start_index, len(candidates)):
        candidate = candidates[candidate_index]
        if calculate_focus_gain(current_state, candidate["effect"], context, focus_index) > 0:
            options.append((candidate_index, candidate))

    options.sort(
        key=lambda item: calculate_additional_units(current_state, item[1]["effect"], context),
        reverse=True,
    )

    for candidate_index, candidate in options:
        merged_state = merge_state(current_state, candidate["effect"], context)
        result = bounded_depth_search(
            candidates,
            context,
            start_index=candidate_index + 1,
            limit=limit,
            current_state=merged_state,
            current_groups=current_groups + [candidate["group"]],
        )
        if result is not None:
            return result
    return None


def choose_focus_target(current_state: Sequence[int] | int, context: CoverageContext) -> int:
    if uses_bitset_mode(context) and isinstance(current_state, int):
        for index in range(len(context.j_groups)):
            if ((current_state >> index) & 1) == 0:
                return index
        return 0

    best_index = 0
    best_gap = -1
    for index, state_value in enumerate(current_state):
        if context.mode == CoverageMode.ONE:
            gap = 0 if state_value > 0 else 1
        elif context.mode == CoverageMode.AT_LEAST_T:
            gap = max(context.quota - state_value.bit_count(), 0)
        else:
            covered = state_value.bit_count()
            required = len(context.s_subsets_by_j[index])
            gap = max(required - covered, 0)
        if gap > best_gap:
            best_gap = gap
            best_index = index
    return best_index


def calculate_focus_gain(
    current_state: Sequence[int] | int,
    candidate_effect: Sequence[int] | int,
    context: CoverageContext,
    focus_index: int,
) -> int:
    if uses_bitset_mode(context) and isinstance(current_state, int) and isinstance(candidate_effect, int):
        return int(((current_state >> focus_index) & 1) == 0 and ((candidate_effect >> focus_index) & 1) > 0)
    if context.mode == CoverageMode.AT_LEAST_T and is_sparse_effect(candidate_effect):
        for target_index, mask in candidate_effect:
            if target_index != focus_index:
                continue
            old_mask = current_state[focus_index]
            merged_mask = old_mask | mask
            return min(context.quota, merged_mask.bit_count()) - min(context.quota, old_mask.bit_count())
        return 0
    if context.mode == CoverageMode.AT_LEAST_T and isinstance(current_state, list) and isinstance(candidate_effect, list):
        old_mask = current_state[focus_index]
        merged_mask = old_mask | candidate_effect[focus_index]
        return min(context.quota, merged_mask.bit_count()) - min(context.quota, old_mask.bit_count())

    old_value = current_state[focus_index]
    if context.mode == CoverageMode.ONE:
        return int(old_value == 0 and candidate_effect[focus_index].bit_count() > 0)
    if context.mode == CoverageMode.AT_LEAST_T:
        merged_mask = old_value | candidate_effect[focus_index]
        return min(context.quota, merged_mask.bit_count()) - min(context.quota, old_value.bit_count())
    new_mask = old_value | candidate_effect[focus_index]
    old_count = old_value.bit_count()
    new_count = new_mask.bit_count()
    return new_count - old_count
