"""Profile and academic-background schemas.

The response shape intentionally matches the fields the existing frontend
reads (``name``, ``photo``, ``year``, ``slot`` ...), so the UI keeps its model
while the API speaks its own vocabulary internally.
"""

from __future__ import annotations

import math
from typing import Literal

from pydantic import Field, field_validator

from app.schemas.common import ApiModel

def _finite(value: float | str, label: str) -> float:
    """Reject NaN/inf before the value reaches Decimal or a database column."""
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} must be a real number.")
    return number


SubjectRole = Literal["Can teach", "Want to learn"]
Level = Literal["Beginner", "Intermediate", "Advanced"]
Visibility = Literal["All students", "My university only", "Hidden from peer search"]

VISIBILITY_TO_DB = {
    "All students": "all_students",
    "My university only": "my_university",
    "Hidden from peer search": "hidden",
}
VISIBILITY_FROM_DB = {value: key for key, value in VISIBILITY_TO_DB.items()}
LEVEL_TO_DB = {"Beginner": "beginner", "Intermediate": "intermediate", "Advanced": "advanced"}
LEVEL_FROM_DB = {value: key for key, value in LEVEL_TO_DB.items()}
ROLE_TO_DB = {"Can teach": "teach", "Want to learn": "learn"}
ROLE_FROM_DB = {value: key for key, value in ROLE_TO_DB.items()}


class SubjectIn(ApiModel):
    name: str = Field(min_length=1, max_length=80)
    role: SubjectRole
    level: Level = "Intermediate"

    @field_validator("name")
    @classmethod
    def trimmed(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Enter a subject name.")
        return cleaned


class SkillIn(ApiModel):
    name: str = Field(min_length=1, max_length=60)
    level: Level = "Intermediate"


class SubjectOut(ApiModel):
    name: str
    role: SubjectRole
    level: Level


class BlockedPeerOut(ApiModel):
    id: str
    name: str


class ProfileOut(ApiModel):
    id: str
    name: str
    photo: str | None = None
    school: str = ""
    course: str = ""
    year: str = ""
    bio: str = ""
    subjects: list[SubjectOut] = []
    language: str = "English"
    slot: str = ""
    format: str = ""
    visibility: str = "All students"
    programme: str | None = None
    email: str | None = None
    role: Literal["student", "admin"] = "student"
    saved: list[str] = []
    blocked: list[BlockedPeerOut] = []
    setup: bool = False


class AcademicIn(ApiModel):
    qualification: str = Field(default="", max_length=80)
    stream: str = Field(default="", max_length=80)
    marks: float | str | None = None
    subjects: str = Field(default="", max_length=300)
    exam: str = Field(default="", max_length=80)
    level: str = Field(default="", max_length=80)
    course: str = Field(default="", max_length=120)
    interest: str = Field(default="", max_length=120)
    district: str = Field(default="", max_length=80)
    budget: float | str | None = None
    type: str = Field(default="", max_length=80)

    @field_validator("marks")
    @classmethod
    def marks_range(cls, value: float | str | None) -> float | str | None:
        if value in (None, ""):
            return None
        number = _finite(value, "Marks")
        if number < 0 or number > 100:
            raise ValueError("Marks must be between 0 and 100.")
        return value

    @field_validator("budget")
    @classmethod
    def budget_positive(cls, value: float | str | None) -> float | str | None:
        if value in (None, ""):
            return None
        if _finite(value, "Budget") < 0:
            raise ValueError("Budget cannot be negative.")
        return value


class AcademicOut(ApiModel):
    qualification: str = ""
    stream: str = ""
    marks: str = ""
    subjects: str = ""
    exam: str = ""
    level: str = ""
    course: str = ""
    interest: str = ""
    district: str = ""
    budget: str = ""
    type: str = ""


class ProfileUpdate(ApiModel):
    photo: str | None = Field(default=None, max_length=100_000)
    name: str | None = Field(default=None, min_length=1, max_length=80)
    school: str | None = Field(default=None, max_length=120)
    course: str | None = Field(default=None, max_length=120)
    year: str | None = Field(default=None, max_length=40)
    bio: str | None = Field(default=None, max_length=600)
    language: str | None = Field(default=None, max_length=40)
    slot: str | None = Field(default=None, max_length=60)
    format: str | None = Field(default=None, max_length=80)
    visibility: Visibility | None = None
    programme: str | None = Field(default=None, max_length=40)
    setup: bool | None = None
    subjects: list[SubjectIn] | None = None
    availability: list[str] | None = None
    skills: list[SkillIn] | None = None
    goals: list[str] | None = None
