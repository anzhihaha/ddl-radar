from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DeadlineCreate(BaseModel):
    """Payload accepted by POST /api/deadlines."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=100)
    course: str = Field(min_length=1, max_length=32)
    due: int = Field(gt=0)

    @field_validator("title", "course", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> object:
        if isinstance(value, str):
            return " ".join(value.split())
        return value


class DeadlineOut(BaseModel):
    """Record returned to the browser."""

    id: str
    title: str
    course: str
    due: int
    createdAt: int


class CourseSummary(BaseModel):
    """Course name plus the number of deadlines in that course."""

    name: str
    count: int


class StatsOut(BaseModel):
    """Aggregated deadline counts for the semester statistics page."""

    total: int
    overdue: int
    critical: int
    soon: int
    safe: int
    by_course: list[CourseSummary]
