from __future__ import annotations

from enum import Enum
from math import comb
from typing import List, Optional

from pydantic import BaseModel, Field, model_validator


class CoverageMode(str, Enum):
    ONE = "ONE"
    AT_LEAST_T = "AT_LEAST_T"
    ALL = "ALL"


class SolverProfile(str, Enum):
    FAST = "FAST"
    BALANCED = "BALANCED"
    STRONG = "STRONG"


class NumbersSelectionRequest(BaseModel):
    m: int = Field(..., ge=45, le=54)
    n: int = Field(..., ge=7, le=25)

    @model_validator(mode="after")
    def validate_values(self) -> "NumbersSelectionRequest":
        if self.n > self.m:
            raise ValueError("n must be less than or equal to m")
        return self


class SolveRequest(BaseModel):
    m: int = Field(..., ge=45, le=54)
    n: int = Field(..., ge=7, le=25)
    k: int = Field(..., ge=4, le=7)
    j: int = Field(..., ge=3, le=7)
    s: int = Field(..., ge=3, le=7)
    mode: CoverageMode = CoverageMode.ONE
    profile: SolverProfile = SolverProfile.BALANCED
    quota: Optional[int] = Field(default=None, ge=1)
    numbers: List[int]
    allow_exact: bool = True
    force_full_candidates: bool = False

    @model_validator(mode="after")
    def validate_values(self) -> "SolveRequest":
        if self.n > self.m:
            raise ValueError("n must be less than or equal to m")
        if len(self.numbers) != self.n:
            raise ValueError("numbers must contain exactly n values")
        if len(set(self.numbers)) != len(self.numbers):
            raise ValueError("numbers must be unique")
        if any(value < 1 or value > self.m for value in self.numbers):
            raise ValueError("numbers must fall within 1..m")
        if self.s > self.j:
            raise ValueError("s must be less than or equal to j")
        if self.j > self.k:
            raise ValueError("j must be less than or equal to k")
        if self.k > self.n:
            raise ValueError("k must be less than or equal to n")
        if self.mode == CoverageMode.AT_LEAST_T and self.quota is None:
            raise ValueError("quota is required for AT_LEAST_T mode")
        if self.mode == CoverageMode.AT_LEAST_T and self.quota is not None and self.quota > comb(self.j, self.s):
            raise ValueError("quota must be less than or equal to the number of distinct s-subsets in each j-group")
        return self


class SelectedNumbersResponse(BaseModel):
    numbers: List[int]


class SolveMetadata(BaseModel):
    profile: SolverProfile
    strategy: str
    candidate_count: int
    target_count: int
    lower_bound: int
    runtime_ms: int
    coverage_verified: bool
    pruned_groups: int
    exact_eligible: bool
    exact_attempted: bool
    exact_succeeded: bool
    exact_skip_reason: str = ""
    sampled_candidates: bool
    restart_count: int
    repair_improvements: int
    storage_name: str = ""


class InvalidGroupIssue(BaseModel):
    group_index: int
    group: List[int]
    reasons: List[str]


class CoverageFailureExample(BaseModel):
    j_group: List[int]
    required_count: int
    covered_count: int
    missing_subsets: List[List[int]]


class VerificationReport(BaseModel):
    is_valid: bool
    status: str
    checked_group_count: int
    valid_group_count: int
    invalid_group_count: int
    duplicate_group_count: int
    j_group_count: int
    satisfied_j_group_count: int
    failed_j_group_count: int
    required_units: int
    covered_units: int
    coverage_rate: float
    invalid_groups: List[InvalidGroupIssue] = Field(default_factory=list)
    missing_examples: List[CoverageFailureExample] = Field(default_factory=list)


class SolveResponse(BaseModel):
    run_id: int
    parameters: SolveRequest
    groups: List[List[int]]
    result_count: int
    metadata: SolveMetadata
    verification: VerificationReport


class VerifySolutionRequest(BaseModel):
    parameters: SolveRequest
    groups: List[List[int]]


class RunSummary(BaseModel):
    run_id: int
    storage_name: str
    created_at: str
    m: int
    n: int
    k: int
    j: int
    s: int
    mode: str
    quota: Optional[int]
    result_count: int
    numbers: List[int]


class RunDetail(RunSummary):
    groups: List[List[int]]


class CompareResponseEntry(BaseModel):
    profile: SolverProfile
    result_count: int
    metadata: SolveMetadata


class CompareResponse(BaseModel):
    profiles: List[CompareResponseEntry]
