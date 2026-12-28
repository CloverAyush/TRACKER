from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

class UserCreate(BaseModel):
    username: str
    password: str

class CreateTask(BaseModel):
    priority_id: int
    t_title: str

class GetPrioritites(BaseModel):
    priority_name: str
    completed_tasks: int
    available_tasks: int
    rank: int

class GetTasks(BaseModel):
    t_title: str
    priority_id: int
    priority_name: str
    is_completed: bool


class PriorityCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    rank: int = Field(ge=1)

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value


class PriorityUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    rank: int | None = Field(default=None, ge=1)

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value


class PriorityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(validation_alias="p_id", serialization_alias="id")
    p_id: int
    name: str
    rank: int
    stats: dict = Field(default_factory=dict)


Difficulty = Literal["easy", "medium", "hard"]


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=255)
    priority_id: int
    difficulty: Difficulty

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title must not be blank")
        return value


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    priority_id: int | None = None
    difficulty: Difficulty | None = None
    is_completed: bool | None = None

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("title must not be blank")
        return value


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(validation_alias="t_id", serialization_alias="id")
    title: str
    priority_id: int = Field(validation_alias="p_id", serialization_alias="priority_id")
    priority_name: str
    difficulty: Difficulty
    is_completed: bool
    task_date: date | None


class DifficultyCounts(BaseModel):
    hard: int
    medium: int
    easy: int


class CompletedTaskStats(BaseModel):
    counts: DifficultyCounts
    total_completed: int
    equivalent_points: int


class DailyPrioritySelectionRequest(BaseModel):
    priority_ids: list[int]
