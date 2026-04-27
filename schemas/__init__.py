from pydantic import BaseModel, Field
from typing import Literal
from datetime import datetime


class Prompt(BaseModel):
    prompt_id: str
    text: str
    system_prompt: str | None = None
    model: str = "llama3"
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2048, ge=1)
    timestamp: datetime
    metadata: dict = {}


class ModelOutput(BaseModel):
    output_id: str
    prompt_id: str
    text: str
    model: str
    adapter: Literal["ollama", "llama.cpp", "mock"]
    finish_reason: Literal["stop", "length", "content_filter", "error"] = "stop"
    tokens: int | None = None
    latency_ms: float | None = None
    timestamp: datetime
    raw_response: dict = {}
    metadata: dict = {}


class Claim(BaseModel):
    text: str
    type: Literal["definitive", "quantitative", "qualitative", "unknown"]
    subject: str | None = None
    predicate: str | None = None
    verified: bool = False


class Score(BaseModel):
    value: float = Field(ge=0.0, le=1.0)
    issues: list[str] = []
    details: dict = {}


class EvaluationScores(BaseModel):
    output_id: str
    grammar: float = Field(ge=0.0, le=1.0)
    grammar_issues: list[str] = []
    specificity: float = Field(ge=0.0, le=1.0)
    specificity_details: dict = {}
    claims: float = Field(ge=0.0, le=1.0)
    extracted_claims: list[Claim] = []
    confidence: float = Field(ge=0.0, le=1.0)
    confidence_signals: list[float] = []
    final: float = Field(ge=0.0, le=1.0)
    weights_used: dict = {}
    timestamp: datetime
    metadata: dict = {}


class HumanFeedback(BaseModel):
    feedback_id: str
    output_id: str
    session_id: str
    verdict: Literal["accept", "reject", "edit"]
    failure_types: list[Literal["grammar", "specificity", "inaccurate", "harmful", "off_topic", "other"]] = []
    original_score: float | None = None
    reviewer_notes: str = ""
    reviewer_id: str = "anonymous"
    timestamp: datetime
    metadata: dict = {}


class CorrectedOutput(BaseModel):
    correction_id: str
    output_id: str
    prompt_id: str
    original_text: str
    corrected_text: str
    source: Literal["accept_by_default", "reviewer_accepted", "reviewer_edited"]
    failure_types: list[str] = []
    original_scores: dict = {}
    feedback_id: str | None = None
    reviewer_id: str = "anonymous"
    correction_type: Literal["minor_edit", "major_edit", "full_rewrite", "auto_accepted"] = "auto_accepted"
    timestamp: datetime
    metadata: dict = {}