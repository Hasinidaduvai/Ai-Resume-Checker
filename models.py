"""
Pydantic schemas shared across the Hiring Intelligence Engine.
"""
from typing import Optional
from pydantic import BaseModel, Field


class JobIntentRequest(BaseModel):
    job_description: str = Field(..., description="Raw job description text")


class CandidateSignals(BaseModel):
    """Behavioral signals used for job-switch intent detection."""
    profile_updated_days_ago: Optional[int] = 999
    applied_recently: Optional[bool] = False
    recruiter_activity: Optional[bool] = False


class CandidateRequest(BaseModel):
    name: str
    resume_text: str = Field(..., description="Raw resume / profile text")
    titles: Optional[list] = Field(
        default_factory=list,
        description="Ordered list of past job titles, oldest first"
    )
    signals: Optional[CandidateSignals] = CandidateSignals()


class MatchRequest(BaseModel):
    job_description: str
    candidates: list[CandidateRequest]
