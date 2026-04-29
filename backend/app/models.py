from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field

class UserProfile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    raw_cv: str = ""
    portfolio: str = ""
    preferences: str = ""
    writing_style: str = "Professional, direct, natural, non-generic."
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Application(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    company: str
    job_title: str
    job_url: str = ""
    job_description: str
    match_score: int = 0
    cv_html: str = ""
    cover_letter_html: str = ""
    custom_answers_json: str = "{}"
    status: str = "draft"
    created_at: datetime = Field(default_factory=datetime.utcnow)
