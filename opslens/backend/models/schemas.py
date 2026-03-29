"""
OpsLens AI — Pydantic schemas.

Design principle: be LENIENT on input (LLM output is fuzzy),
strict on output shape.  Use model_config extra='ignore' so
unexpected LLM fields never cause 500s.
"""

from __future__ import annotations
from typing import Any, Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator


class AutoFix(BaseModel):
    model_config = {"extra": "ignore"}
    action: str = "flag_for_review"
    description: str = ""
    confidence: str = "low"
    example: Optional[str] = None


class Issue(BaseModel):
    model_config = {"extra": "ignore"}
    id: str = ""
    type: str = "other"
    severity: str = "low"
    title: str = ""
    description: str = ""
    affected_rows: Union[int, list[int], str] = 0
    affected_columns: list[str] = Field(default_factory=list)
    auto_fix: AutoFix = Field(default_factory=AutoFix)

    @field_validator("severity", mode="before")
    @classmethod
    def normalise_severity(cls, v: Any) -> str:
        return str(v).lower() if v else "low"

    @field_validator("auto_fix", mode="before")
    @classmethod
    def coerce_autofix(cls, v: Any) -> Any:
        return v if v is not None else {}


class Recommendation(BaseModel):
    model_config = {"extra": "ignore"}
    priority: int = 1
    title: str = ""
    detail: str = ""
    impact: str = ""


class AnomalyResult(BaseModel):
    anomaly_rows: list[int] = Field(default_factory=list)
    anomaly_scores: list[float] = Field(default_factory=list)
    contamination: float = 0.05
    n_estimators: int = 200
    features_used: list[str] = Field(default_factory=list)
    top_anomalies: list[dict[str, Any]] = Field(default_factory=list)


class ColumnProfile(BaseModel):
    name: str
    dtype: str
    missing_count: int = 0
    missing_pct: float = 0.0
    unique_count: int = 0
    sample_values: list[str] = Field(default_factory=list)
    is_numeric: bool = False
    min: Optional[float] = None
    max: Optional[float] = None
    mean: Optional[float] = None
    std: Optional[float] = None


class PreAnalysis(BaseModel):
    duplicate_count: int = 0
    duplicate_rows: list[int] = Field(default_factory=list)
    missing_by_column: dict[str, list[int]] = Field(default_factory=dict)
    stale_count: int = 0
    stale_rows: list[dict[str, Any]] = Field(default_factory=list)
    placeholder_count: int = 0
    placeholder_rows: list[dict[str, Any]] = Field(default_factory=list)
    column_profiles: list[ColumnProfile] = Field(default_factory=list)
    anomaly: AnomalyResult = Field(default_factory=AnomalyResult)


class AnalysisResponse(BaseModel):
    filename: str
    row_count: int
    col_count: int
    health_score: int
    summary: str
    issues: list[Issue] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    quick_wins: list[str] = Field(default_factory=list)
    pre_analysis: PreAnalysis = Field(default_factory=PreAnalysis)
    session_id: str = ""


class ExportMode(BaseModel):
    mode: Literal["cleaned", "flagged", "anomalies"]
    session_id: str
