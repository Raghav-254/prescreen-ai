from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from sqlmodel import Column, Field, JSON, SQLModel


# -------------------- Enums --------------------

class CandidateState(str, Enum):
    pending = "pending"
    calling = "calling"
    screen_complete = "screen_complete"
    advanced = "advanced"
    rejected = "rejected"
    failed = "failed"


class CallState(str, Enum):
    initiated = "initiated"
    completed = "completed"
    failed = "failed"
    no_answer = "no_answer"


# -------------------- Tables --------------------

class Campaign(SQLModel, table=True):
    __tablename__ = "campaigns"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    role_title: str
    stack_requirements: list[dict] = Field(sa_column=Column(JSON))
    comp_band: dict = Field(sa_column=Column(JSON))
    max_notice_days: int
    location_requirement: dict = Field(sa_column=Column(JSON))
    work_auth_requirement: str
    custom_questions: list[str] = Field(sa_column=Column(JSON), default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Candidate(SQLModel, table=True):
    __tablename__ = "candidates"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    campaign_id: UUID = Field(foreign_key="campaigns.id", index=True)
    name: str
    phone: str = Field(index=True)
    resume_link: Optional[str] = None
    state: CandidateState = Field(default=CandidateState.pending)

    fit_score: Optional[int] = None
    hard_dq_flag: Optional[bool] = None
    score_breakdown: Optional[list[dict]] = Field(sa_column=Column(JSON), default=None)

    recruiter_decision: Optional[str] = None
    recruiter_note: Optional[str] = None
    decision_at: Optional[datetime] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Call(SQLModel, table=True):
    __tablename__ = "calls"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    candidate_id: UUID = Field(foreign_key="candidates.id", index=True)
    bolna_call_id: str = Field(unique=True, index=True)
    state: CallState = Field(default=CallState.initiated)
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    transcript_url: Optional[str] = None
    transcript_text: Optional[str] = None
    recording_url: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Extraction(SQLModel, table=True):
    __tablename__ = "extractions"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    call_id: UUID = Field(foreign_key="calls.id", index=True)

    current_comp: Optional[dict] = Field(sa_column=Column(JSON), default=None)
    expected_comp: Optional[dict] = Field(sa_column=Column(JSON), default=None)
    notice_period_days: Optional[int] = None
    location_preference: Optional[dict] = Field(sa_column=Column(JSON), default=None)
    work_auth: Optional[str] = None
    stack_experience: Optional[list[dict]] = Field(sa_column=Column(JSON), default=None)
    interest_level: Optional[int] = None
    custom_answers: Optional[dict] = Field(sa_column=Column(JSON), default=None)
    raw_json: dict = Field(sa_column=Column(JSON))
    extracted_at: datetime = Field(default_factory=datetime.utcnow)
