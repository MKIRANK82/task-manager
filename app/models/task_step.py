from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TaskStepCreate(BaseModel):
    task_id: int
    description: str = Field(
        min_length=1,
        max_length=500,
    )
    sort_order: int = 0


class TaskStepUpdate(BaseModel):
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=500,
    )
    sort_order: int | None = None


class TaskStep(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    step_id: int
    task_id: int
    description: str
    is_completed: bool
    sort_order: int
    created_at: datetime
    completed_at: datetime | None
    completed_by: str | None