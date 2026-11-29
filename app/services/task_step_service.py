from datetime import datetime

from app.models.task_step import (
    TaskStep,
    TaskStepCreate,
    TaskStepUpdate,
)
from app.repositories.task_repository import (
    TaskRepository,
)
from app.repositories.task_step_repository import (
    TaskStepRepository,
)


class TaskStepService:

    def __init__(
        self,
        repository: TaskStepRepository,
        task_repository: TaskRepository,
    ) -> None:

        self.repository = repository
        self.task_repository = task_repository

    def create(
        self,
        step: TaskStepCreate,
    ) -> TaskStep:

        task = self.task_repository.get_by_id(
            step.task_id
        )

        if task is None:
            raise ValueError(
                f"Task ID {step.task_id} "
                "does not exist."
            )

        entity = self.repository.create(step)

        return TaskStep.model_validate(entity)

    def get_by_id(
        self,
        step_id: int,
    ) -> TaskStep | None:

        entity = self.repository.get_by_id(
            step_id
        )

        if entity is None:
            return None

        return TaskStep.model_validate(entity)

    def get_by_task_id(
        self,
        task_id: int,
    ) -> list[TaskStep]:

        entities = self.repository.get_by_task_id(
            task_id
        )

        return [
            TaskStep.model_validate(entity)
            for entity in entities
        ]

    def update(
        self,
        step_id: int,
        step: TaskStepUpdate,
    ) -> TaskStep | None:

        entity = self.repository.update(
            step_id,
            step,
        )

        if entity is None:
            return None

        return TaskStep.model_validate(entity)

    def complete(
        self,
        step_id: int,
        completed_by: str = "Kiran",
    ) -> TaskStep | None:

        entity = self.repository.complete(
            step_id,
            completed_at=datetime.now(),
            completed_by=(
                completed_by.strip() or "Kiran"
            ),
        )

        if entity is None:
            return None

        return TaskStep.model_validate(entity)


    def uncomplete(
        self,
        step_id: int,
    ) -> TaskStep | None:

        entity = self.repository.uncomplete(
            step_id
        )

        if entity is None:
            return None

        return TaskStep.model_validate(entity)

    def delete(
        self,
        step_id: int,
    ) -> bool:

        return self.repository.delete(step_id)