from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Query,
    Request,
    status,
)

from app.config.dependencies import get_task_dependency_service
from app.models.task_dependency import TaskDependencyCreate

from app.services.task_dependency_service import (
    TaskDependencyService,
)

from app.config.dependencies import get_task_service
from app.errors.api_exception import ApiException
from app.models.api_response import ApiResponse
from app.models.task import (
    Task,
    TaskCreate,
    TaskDashboard,
    TaskListResult,
    TaskPriority,
    TaskStatus,
    TaskTreeNode,
    TaskType,
    TaskUpdate,
)
from app.services.task_service import TaskService

from app.config.dependencies import get_task_activity_service

from app.models.task_activity import (
    ActivityType,
    TaskActivityCreate,
)

from app.services.task_activity_service import (
    TaskActivityService,
)

from pydantic import BaseModel


class TaskCommentRequest(BaseModel):
    message: str
    created_by: str = "Kiran"

class TaskDependencyRequest(BaseModel):
    depends_on_task_number: str
    created_by: str = "Kiran"

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
)


@router.post(
    "/by-number/{task_number}/dependencies",
    response_model=ApiResponse[dict[str, object]],
    status_code=status.HTTP_201_CREATED,
)
def add_task_dependency_by_number(
    request: Request,
    task_number: str,
    dependency: TaskDependencyRequest,
    service: TaskService = Depends(
        get_task_service
    ),
    dependency_service: TaskDependencyService = Depends(
        get_task_dependency_service
    ),
) -> ApiResponse[dict[str, object]]:

    task = service.get_by_task_number(
        task_number
    )

    if task is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=(
                f"Task number {task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    depends_on_task = service.get_by_task_number(
        dependency.depends_on_task_number
    )

    if depends_on_task is None:
        raise ApiException(
            code="DEPENDENCY_TASK_NOT_FOUND",
            message=(
                "Dependency task number "
                f"{dependency.depends_on_task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    try:
        created_dependency = (
            dependency_service.add_dependency(
                TaskDependencyCreate(
                    task_id=task.task_id,
                    depends_on_task_id=(
                        depends_on_task.task_id
                    ),
                    created_by=(
                        dependency.created_by.strip()
                        or "Kiran"
                    ),
                )
            )
        )

    except ValueError as error:
        raise ApiException(
            code="INVALID_TASK_DEPENDENCY",
            message=str(error),
            status_code=status.HTTP_409_CONFLICT,
        ) from error

    return ApiResponse[dict[str, object]](
        success=True,
        code="TASK_DEPENDENCY_CREATED",
        message="Task dependency created successfully.",
        data={
            "task_id": task.task_id,
            "task_number": task.task_number,
            "depends_on_task_id": depends_on_task.task_id,
            "depends_on_task_number": (
                depends_on_task.task_number
            ),
            "dependency": serialize_dependency(
                created_dependency
            ),
        },
        correlation_id=request.state.correlation_id,
    )

@router.delete(
    "/by-number/{task_number}/dependencies/{depends_on_task_number}",
    response_model=ApiResponse[dict[str, object]],
)
def delete_task_dependency_by_number(
    request: Request,
    task_number: str,
    depends_on_task_number: str,
    service: TaskService = Depends(
        get_task_service
    ),
    dependency_service: TaskDependencyService = Depends(
        get_task_dependency_service
    ),
) -> ApiResponse[dict[str, object]]:

    task = service.get_by_task_number(
        task_number
    )

    if task is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=(
                f"Task number {task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    depends_on_task = service.get_by_task_number(
        depends_on_task_number
    )

    if depends_on_task is None:
        raise ApiException(
            code="DEPENDENCY_TASK_NOT_FOUND",
            message=(
                f"Dependency task number "
                f"{depends_on_task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    dependencies = dependency_service.get_dependencies(
        task.task_id
    )

    dependency_id = None

    for item in dependencies:

        dependency_task = item["task"]

        if (
            dependency_task.task_id
            == depends_on_task.task_id
        ):
            dependency_id = item["dependency_id"]
            break

    if dependency_id is None:
        raise ApiException(
            code="TASK_DEPENDENCY_NOT_FOUND",
            message=(
                f"Task {task_number} does not depend on "
                f"task {depends_on_task_number}."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    deleted = dependency_service.remove_dependency(
        dependency_id=dependency_id,
        removed_by="Kiran",
    )

    if not deleted:
        raise ApiException(
            code="TASK_DEPENDENCY_NOT_FOUND",
            message="Task dependency was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ApiResponse[dict[str, object]](
        success=True,
        code="TASK_DEPENDENCY_REMOVED",
        message="Task dependency removed successfully.",
        data={
            "task_number": task.task_number,
            "depends_on_task_number": (
                depends_on_task.task_number
            ),
            "dependency_id": dependency_id,
        },
        correlation_id=request.state.correlation_id,
    )

@router.get(
    "/by-number/{task_number}/dependencies",
    response_model=ApiResponse[dict[str, object]],
)
def get_task_dependencies_by_number(
    request: Request,
    task_number: str,
    service: TaskService = Depends(
        get_task_service
    ),
    dependency_service: TaskDependencyService = Depends(
        get_task_dependency_service
    ),
) -> ApiResponse[dict[str, object]]:

    task = service.get_by_task_number(
        task_number
    )

    if task is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=(
                f"Task number {task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    dependencies = dependency_service.get_dependencies(
        task.task_id
    )

    required_by = dependency_service.get_required_by(
        task.task_id
    )

    dependency_state = (
        dependency_service.get_dependency_state(
            task.task_id
        )
    )

    return ApiResponse[dict[str, object]](
        success=True,
        code="TASK_DEPENDENCIES_RETRIEVED",
        message="Task dependencies retrieved successfully.",
        data={
            "task_id": task.task_id,
            "task_number": task.task_number,

            "dependencies": [
                serialize_dependency(item)
                for item in dependencies
            ],

            "required_by": [
                serialize_dependency(item)
                for item in required_by
            ],

            "dependency_state": serialize_dependency_state(
                dependency_state
            ),
        },
        correlation_id=request.state.correlation_id,
    )


@router.get(
    "/by-number/{task_number}/activities",
    response_model=ApiResponse[list[dict[str, object]]],
)
def get_task_activities_by_number(
    request: Request,
    task_number: str,
    service: TaskService = Depends(
        get_task_service
    ),
    activity_service: TaskActivityService = Depends(
        get_task_activity_service
    ),
) -> ApiResponse[list[dict[str, object]]]:

    task = service.get_by_task_number(
        task_number
    )

    if task is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=(
                f"Task number {task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    activities = activity_service.get_by_task_id(
        task.task_id
    )

    activity_data = [
        {
            "activity_id": activity.activity_id,
            "task_id": activity.task_id,
            "task_number": task.task_number,
            "activity_type": (
                activity.activity_type.value
                if hasattr(activity.activity_type, "value")
                else str(activity.activity_type)
            ),
            "title": activity.title,
            "message": activity.message,
            "created_by": activity.created_by,
            "created_at": activity.created_at,
        }
        for activity in activities
    ]

    return ApiResponse[list[dict[str, object]]](
        success=True,
        code="TASK_ACTIVITIES_RETRIEVED",
        message="Task activities retrieved successfully.",
        data=activity_data,
        correlation_id=request.state.correlation_id,
    )


@router.post(
    "/by-number/{task_number}/activities",
    response_model=ApiResponse[dict[str, object]],
    status_code=status.HTTP_201_CREATED,
)
def add_task_activity_by_number(
    request: Request,
    task_number: str,
    activity: TaskCommentRequest,
    service: TaskService = Depends(
        get_task_service
    ),
    activity_service: TaskActivityService = Depends(
        get_task_activity_service
    ),
) -> ApiResponse[dict[str, object]]:

    task = service.get_by_task_number(
        task_number
    )

    if task is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=(
                f"Task number {task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    cleaned_message = activity.message.strip()

    if not cleaned_message:
        raise ApiException(
            code="INVALID_ACTIVITY",
            message="Activity message cannot be empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    created_activity = activity_service.create(
        TaskActivityCreate(
            task_id=task.task_id,
            activity_type=ActivityType.COMMENT,
            title="Comment",
            message=cleaned_message,
            created_by=(
                activity.created_by.strip()
                or "Kiran"
            ),
        )
    )

    return ApiResponse[dict[str, object]](
        success=True,
        code="TASK_ACTIVITY_CREATED",
        message="Task activity created successfully.",
        data={
            "activity_id": created_activity.activity_id,
            "task_id": task.task_id,
            "task_number": task.task_number,
            "activity_type": "comment",
            "title": "Comment",
            "message": cleaned_message,
            "created_by": (
                activity.created_by.strip()
                or "Kiran"
            ),
        },
        correlation_id=request.state.correlation_id,
    )


@router.post(
    "",
    response_model=ApiResponse[Task],
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    request: Request,
    task: TaskCreate,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[Task]:
    try:
        task_entity = service.create(task)
    except ValueError as error:
        raise ApiException(
            code="INVALID_PARENT_TASK",
            message=str(error),
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from error

    return ApiResponse[Task](
        success=True,
        code="TASK_CREATED",
        message="Task created successfully.",
        data=Task.model_validate(task_entity),
        correlation_id=request.state.correlation_id,
    )


@router.get(
    "",
    response_model=ApiResponse[TaskListResult],
)
def get_tasks(
    request: Request,
    task_status: Annotated[
        TaskStatus | None,
        Query(alias="status"),
    ] = None,
    priority: TaskPriority | None = None,
    task_type: TaskType | None = None,
    parent_task_id: Annotated[
        int | None,
        Query(ge=0),
    ] = None,
    assigned_to: str | None = None,
    category: str | None = None,
    search: Annotated[
        str | None,
        Query(min_length=1, max_length=200),
    ] = None,
    tag: Annotated[
        str | None,
        Query(min_length=1, max_length=100),
    ] = None,
    is_important: bool | None = None,
    is_urgent: bool | None = None,
    planned_today: bool = False,
    due_today: bool = False,
    overdue: bool = False,
    page: Annotated[
        int,
        Query(ge=1),
    ] = 1,
    page_size: Annotated[
        int,
        Query(ge=1, le=200),
    ] = 50,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[TaskListResult]:
    result = service.get_filtered(
        task_status=task_status,
        priority=priority,
        task_type=task_type,
        parent_task_id=parent_task_id,
        assigned_to=assigned_to,
        category=category,
        search=search,
        tag=tag,
        is_important=is_important,
        is_urgent=is_urgent,
        planned_today=planned_today,
        due_today=due_today,
        overdue=overdue,
        page=page,
        page_size=page_size,
    )

    return ApiResponse[TaskListResult](
        success=True,
        code="TASKS_RETRIEVED",
        message="Tasks retrieved successfully.",
        data=result,
        correlation_id=request.state.correlation_id,
    )


@router.get(
    "/tree",
    response_model=ApiResponse[list[TaskTreeNode]],
)
def get_task_tree(
    request: Request,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[list[TaskTreeNode]]:
    tree = service.get_tree()

    return ApiResponse[list[TaskTreeNode]](
        success=True,
        code="TASK_TREE_RETRIEVED",
        message="Task tree retrieved successfully.",
        data=tree,
        correlation_id=request.state.correlation_id,
    )


@router.get(
    "/dashboard",
    response_model=ApiResponse[TaskDashboard],
)
def get_task_dashboard(
    request: Request,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[TaskDashboard]:
    dashboard = service.get_dashboard()

    return ApiResponse[TaskDashboard](
        success=True,
        code="TASK_DASHBOARD_RETRIEVED",
        message="Task dashboard retrieved successfully.",
        data=dashboard,
        correlation_id=request.state.correlation_id,
    )

@router.get(
    "/by-number/{task_number}",
    response_model=ApiResponse[Task],
)
def get_task_by_number(
    request: Request,
    task_number: str,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[Task]:

    task_entity = service.get_by_task_number(
        task_number
    )

    if task_entity is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=(
                f"Task number {task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ApiResponse[Task](
        success=True,
        code="TASK_RETRIEVED",
        message="Task retrieved successfully.",
        data=Task.model_validate(task_entity),
        correlation_id=request.state.correlation_id,
    )


@router.get(
    "/{task_id}",
    response_model=ApiResponse[Task],
)
def get_task(
    request: Request,
    task_id: int,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[Task]:
    task_entity = service.get_by_id(task_id)

    if task_entity is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=f"Task {task_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ApiResponse[Task](
        success=True,
        code="TASK_RETRIEVED",
        message="Task retrieved successfully.",
        data=Task.model_validate(task_entity),
        correlation_id=request.state.correlation_id,
    )

@router.put(
    "/by-number/{task_number}",
    response_model=ApiResponse[Task],
)
def update_task_by_number(
    request: Request,
    task_number: str,
    task: TaskUpdate,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[Task]:

    existing = service.get_by_task_number(
        task_number
    )

    if existing is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=(
                f"Task number {task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    try:
        task_entity = service.update(
            existing.task_id,
            task,
        )
    except ValueError as error:
        raise ApiException(
            code="INVALID_TASK_UPDATE",
            message=str(error),
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from error

    return ApiResponse[Task](
        success=True,
        code="TASK_UPDATED",
        message="Task updated successfully.",
        data=Task.model_validate(task_entity),
        correlation_id=request.state.correlation_id,
    )

@router.put(
    "/{task_id}",
    response_model=ApiResponse[Task],
)
def update_task(
    request: Request,
    task_id: int,
    task: TaskUpdate,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[Task]:
    try:
        task_entity = service.update(
            task_id,
            task,
        )
    except ValueError as error:
        raise ApiException(
            code="INVALID_TASK_UPDATE",
            message=str(error),
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from error

    if task_entity is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=f"Task {task_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ApiResponse[Task](
        success=True,
        code="TASK_UPDATED",
        message="Task updated successfully.",
        data=Task.model_validate(task_entity),
        correlation_id=request.state.correlation_id,
    )

@router.delete(
    "/by-number/{task_number}/hierarchy",
    response_model=ApiResponse[dict[str, object]],
)
def delete_task_hierarchy_by_number(
    request: Request,
    task_number: str,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[dict[str, object]]:

    task = service.get_by_task_number(
        task_number
    )

    if task is None:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=(
                f"Task number {task_number} "
                "was not found."
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    try:
        result = service.delete_hierarchy(
            task_id=task.task_id,
            deleted_by="Kiran",
        )
    except ValueError as error:
        raise ApiException(
            code="TASK_HIERARCHY_DELETE_NOT_ALLOWED",
            message=str(error),
            status_code=status.HTTP_409_CONFLICT,
        ) from error

    return ApiResponse[dict[str, object]](
        success=True,
        code="TASK_HIERARCHY_DELETED",
        message="Task hierarchy deleted successfully.",
        data=result,
        correlation_id=request.state.correlation_id,
    )

@router.delete(
    "/{task_id}",
    response_model=ApiResponse[None],
)
def delete_task(
    request: Request,
    task_id: int,
    service: TaskService = Depends(
        get_task_service
    ),
) -> ApiResponse[None]:
    try:
        deleted = service.delete(task_id)
    except ValueError as error:
        raise ApiException(
            code="TASK_HAS_ACTIVE_CHILDREN",
            message=str(error),
            status_code=status.HTTP_409_CONFLICT,
        ) from error

    if not deleted:
        raise ApiException(
            code="TASK_NOT_FOUND",
            message=f"Task {task_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ApiResponse[None](
        success=True,
        code="TASK_DELETED",
        message="Task deleted successfully.",
        data=None,
        correlation_id=request.state.correlation_id,
    )

def serialize_dependency(value):
    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, list):
        return [
            serialize_dependency(item)
            for item in value
        ]

    if isinstance(value, tuple):
        return [
            serialize_dependency(item)
            for item in value
        ]

    if isinstance(value, dict):
        return {
            key: serialize_dependency(item)
            for key, item in value.items()
        }

    # SQLAlchemy TaskEntity
    if hasattr(value, "task_id") and hasattr(
        value,
        "task_number",
    ):
        return {
            "task_id": value.task_id,
            "task_number": value.task_number,
            "short_description": value.short_description,
            "status": (
                value.status.value
                if hasattr(value.status, "value")
                else str(value.status)
            ),
        }

    # Other SQLAlchemy/model objects
    if hasattr(value, "__dict__"):
        return {
            key: serialize_dependency(item)
            for key, item in vars(value).items()
            if not key.startswith("_")
        }

    return str(value)


def serialize_dependency(value):
    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, list):
        return [
            serialize_dependency(item)
            for item in value
        ]

    if isinstance(value, tuple):
        return [
            serialize_dependency(item)
            for item in value
        ]

    if isinstance(value, dict):
        return {
            key: serialize_dependency(item)
            for key, item in value.items()
        }

    # SQLAlchemy TaskEntity
    if hasattr(value, "task_id") and hasattr(
        value,
        "task_number",
    ):
        return {
            "task_id": value.task_id,
            "task_number": value.task_number,
            "short_description": value.short_description,
            "status": (
                value.status.value
                if hasattr(value.status, "value")
                else str(value.status)
            ),
        }

    # Other SQLAlchemy/model objects
    if hasattr(value, "__dict__"):
        return {
            key: serialize_dependency(item)
            for key, item in vars(value).items()
            if not key.startswith("_")
        }

    return str(value)


# Below is helper function
def serialize_dependency(value):
    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, list):
        return [
            serialize_dependency(item)
            for item in value
        ]

    if isinstance(value, tuple):
        return [
            serialize_dependency(item)
            for item in value
        ]

    if isinstance(value, dict):
        return {
            key: serialize_dependency(item)
            for key, item in value.items()
        }

    # SQLAlchemy TaskEntity
    if hasattr(value, "task_id") and hasattr(
        value,
        "task_number",
    ):
        return {
            "task_id": value.task_id,
            "task_number": value.task_number,
            "short_description": value.short_description,
            "status": (
                value.status.value
                if hasattr(value.status, "value")
                else str(value.status)
            ),
        }

    # Other SQLAlchemy/model objects
    if hasattr(value, "__dict__"):
        return {
            key: serialize_dependency(item)
            for key, item in vars(value).items()
            if not key.startswith("_")
        }

    return str(value)


def serialize_dependency_state(value):
    return serialize_dependency(value)