"""Pydantic request/response schemas (API contracts)."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.models import CallState, CandidateState


# -------------------- Campaign --------------------

class StackRequirement(BaseModel):
    stack: str
    min_yoe: int = Field(ge=0, le=30)


class CompBand(BaseModel):
    fixed_min: int = Field(ge=0)
    fixed_max: int = Field(ge=0)
    currency: str = "INR"


class LocationRequirement(BaseModel):
    mode: str  # onsite | hybrid | remote
    city: Optional[str] = None


class CampaignCreate(BaseModel):
    role_title: str = Field(min_length=3, max_length=200)
    stack_requirements: list[StackRequirement]
    comp_band: CompBand
    max_notice_days: int = Field(ge=0, le=365)
    location_requirement: LocationRequirement
    work_auth_requirement: str
    custom_questions: list[str] = Field(default_factory=list, max_length=2)


class CampaignRead(BaseModel):
    id: UUID
    role_title: str
    stack_requirements: list[dict]
    comp_band: dict
    max_notice_days: int
    location_requirement: dict
    work_auth_requirement: str
    custom_questions: list[str]
    created_at: datetime
    updated_at: datetime


class CampaignSummary(BaseModel):
    id: UUID
    role_title: str
    candidate_count: int
    pending_count: int
    created_at: datetime


# -------------------- Candidate --------------------

class CandidateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    phone: str
    resume_link: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def validate_e164(cls, v: str) -> str:
        cleaned = v.strip().replace(" ", "").replace("-", "")
        if not cleaned.startswith("+") or not cleaned[1:].isdigit() or not (8 <= len(cleaned[1:]) <= 15):
            raise ValueError("phone must be in E.164 format, e.g. +919876543210")
        return cleaned


class CandidateListItem(BaseModel):
    id: UUID
    name: str
    phone_masked: str
    state: CandidateState
    fit_score: Optional[int]
    hard_dq_flag: Optional[bool]
    updated_at: datetime


class CandidateDetail(BaseModel):
    id: UUID
    campaign_id: UUID
    name: str
    phone: str
    resume_link: Optional[str]
    state: CandidateState
    fit_score: Optional[int]
    hard_dq_flag: Optional[bool]
    score_breakdown: Optional[list[dict]]
    recruiter_decision: Optional[str]
    recruiter_note: Optional[str]
    decision_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    campaign: Optional[dict] = None
    call: Optional[dict] = None
    extraction: Optional[dict] = None


class DecisionUpdate(BaseModel):
    decision: str  # "advance" | "reject"
    note: Optional[str] = None

    @field_validator("decision")
    @classmethod
    def validate_decision(cls, v: str) -> str:
        if v not in ("advance", "reject"):
            raise ValueError("decision must be 'advance' or 'reject'")
        return v


# -------------------- Call --------------------

class CallTriggerResponse(BaseModel):
    call_id: UUID
    bolna_call_id: str
    state: CallState
