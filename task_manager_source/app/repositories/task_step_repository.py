from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.task_step import (
    TaskStepCreate,
    TaskStepUpdate,
)
from app.models.task_step_entity import (
    TaskStepEntity,
)


class TaskStepRepository:

    def __init__(
        self,
        database: Session,
    ) -> None:
        self.database = database

    def create(
        self,
        step: TaskStepCreate,
    ) -> TaskStepEntity:

        entity = TaskStepEntity(
            task_id=step.task_id,
            description=step.description.strip(),
            sort_order=step.sort_order,
        )

        self.database.add(entity)
        self.database.commit()
        self.database.refresh(entity)

        return entity

    def get_by_id(
        self,
        step_id: int,
    ) -> TaskStepEntity | None:

        return self.database.get(
            TaskStepEntity,
            step_id,
        )

    def get_by_task_id(
        self,
        task_id: int,
    ) -> list[TaskStepEntity]:

        statement = (
            select(TaskStepEntity)
            .where(
                TaskStepEntity.task_id == task_id
            )
            .order_by(
                TaskStepEntity.sort_order,
                TaskStepEntity.step_id,
            )
        )

        return list(
            self.database.scalars(
                statement
            ).all()
        )

    def update(
        self,
        step_id: int,
        step: TaskStepUpdate,
    ) -> TaskStepEntity | None:

        entity = self.get_by_id(step_id)

        if entity is None:
            return None

        changes = step.model_dump(
            exclude_unset=True
        )

        for field, value in changes.items():

            if (
                field == "description"
                and value is not None
            ):
                value = value.strip()

            setattr(
                entity,
                field,
                value,
            )

        self.database.commit()
        self.database.refresh(entity)

        return entity

    def delete(
        self,
        step_id: int,
    ) -> bool:

        entity = self.get_by_id(step_id)

        if entity is None:
            return False

        self.database.delete(entity)
        self.database.commit()

        return True

    def complete(
    self,
    step_id: int,
    *,
    completed_at,
    completed_by: str,
    ) -> TaskStepEntity | None:

        entity = self.get_by_id(step_id)

        if entity is None:
            return None

        entity.is_completed = True
        entity.completed_at = completed_at
        entity.completed_by = completed_by

        self.database.commit()
        self.database.refresh(entity)

        return entity


    def uncomplete(
        self,
        step_id: int,
    ) -> TaskStepEntity | None:

        entity = self.get_by_id(step_id)

        if entity is None:
            return None

        entity.is_completed = False
        entity.completed_at = None
        entity.completed_by = None

        self.database.commit()
        self.database.refresh(entity)

        return entity