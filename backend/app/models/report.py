from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class Improvement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dimension: str
    priority: int = Field(ge=1, le=3)
    evidence: str = Field(min_length=1, max_length=500)
    issue: str = Field(min_length=1, max_length=800)
    suggestion: str = Field(min_length=1, max_length=1000)
    rewrite: str = Field(max_length=1500)
    next_drill: str = Field(min_length=1, max_length=500)
    citation_ids: list[str] = Field(default_factory=list, max_length=3)

class Strength(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=800)
    evidence: str = Field(min_length=1, max_length=500)

class AnalysisCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    raw_score_estimate: float | None = Field(default=None, ge=0, le=5)
    dimensions: list[dict] = Field(default_factory=list, max_length=6)
    strengths: list[Strength] = Field(default_factory=list, max_length=2)
    improvements: list[Improvement] = Field(min_length=1, max_length=3)
    confidence: Literal["low", "medium", "high"]
    unassessed_dimensions: list[str] = Field(default_factory=list)
