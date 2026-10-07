import httpx

from mcp.server import MCPServer
from enum import StrEnum

mcp = MCPServer("Task Manager REST MCP")

API_BASE_URL = "http://127.0.0.1:8050/api/v1"


@mcp.tool()
def ping() -> dict:
    """Check whether the Task Manager REST API is available."""

    try:
        response = httpx.get(
            f"{API_BASE_URL}/tasks",
            params={"page": 1, "page_size": 1},
            timeout=5.0,
        )

        response.raise_for_status()

        return {
            "success": True,
            "message": "Task Manager REST API is available",
            "api_url": API_BASE_URL,
        }

    except httpx.RequestError as error:
        return {
            "success": False,
            "message": f"Cannot connect to REST API: {error}",
        }

    except httpx.HTTPStatusError as error:
        return {
            "success": False,
            "message": (
                f"REST API returned HTTP "
                f"{error.response.status_code}"
            ),
        }


@mcp.tool()
def get_task_by_number(
    task_number: str,
) -> dict:
    """
    Get a task using its human-friendly task number.

    Examples:
    6
    6.1
    6.1.2
    """

    try:
        response = httpx.get(
            f"{API_BASE_URL}/tasks/by-number/{task_number}",
            timeout=10.0,
        )

        if response.status_code == 404:
            return {
                "success": False,
                "message": f"Task {task_number} was not found",
            }

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "task": result.get("data"),
        }

    except httpx.RequestError as error:
        return {
            "success": False,
            "message": f"Cannot connect to REST API: {error}",
        }

    except httpx.HTTPStatusError as error:
        return {
            "success": False,
            "message": (
                f"REST API returned HTTP "
                f"{error.response.status_code}: "
                f"{error.response.text}"
            ),
        }



class TaskStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    CLOSED = "closed"


class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@mcp.tool()
def list_tasks(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    search: str | None = None,
    tag: str | None = None,
    is_important: bool | None = None,
    is_urgent: bool | None = None,
) -> dict:
    """
    List and search tasks.

    Filters can be combined.

    Examples:
    - Find all in-progress tasks.
    - Find tasks tagged ai-action.
    - Find important and urgent tasks.
    - Search tasks containing a word.
    """

    params = {
        "status": status.value if status else None,
        "priority": priority.value if priority else None,
        "search": search,
        "tag": tag,
        "is_important": is_important,
        "is_urgent": is_urgent,
        "page": 1,
        "page_size": 100,
    }

    # Do not send unused query parameters.
    params = {
        key: value
        for key, value in params.items()
        if value is not None
    }

    try:
        response = httpx.get(
            f"{API_BASE_URL}/tasks",
            params=params,
            timeout=10.0,
        )

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "result": result.get("data"),
        }

    except httpx.RequestError as error:
        return {
            "success": False,
            "message": f"Cannot connect to REST API: {error}",
        }

    except httpx.HTTPStatusError as error:
        return {
            "success": False,
            "message": (
                f"REST API returned HTTP "
                f"{error.response.status_code}: "
                f"{error.response.text}"
            ),
        }

class TaskType(StrEnum):
    TASK = "task"
    BUG = "bug"
    FEATURE = "feature"
    RESEARCH = "research"
    SUPPORT = "support"

@mcp.tool()
def create_task(
    short_description: str,
    description: str | None = None,
    priority: TaskPriority = TaskPriority.MEDIUM,
    task_type: TaskType = TaskType.TASK,
    is_important: bool = False,
    is_urgent: bool = False,
    category: str | None = None,
    tags: list[str] | None = None,
) -> dict:
    """
    Create a new top-level task.

    Use this when a new independent task needs to be created.
    For a child task, use the subtask tool instead.
    """

    payload = {
        "parent_task_id": 0,
        "short_description": short_description,
        "description": description,
        "priority": priority.value,
        "task_type": task_type.value,
        "is_important": is_important,
        "is_urgent": is_urgent,
        "category": category,
        "tags": tags or [],
        "created_by": "Kiran",
    }

    try:
        response = httpx.post(
            f"{API_BASE_URL}/tasks",
            json=payload,
            timeout=10.0,
        )

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "message": "Task created successfully",
            "task": result.get("data"),
        }

    except httpx.RequestError as error:
        return {
            "success": False,
            "message": f"Cannot connect to REST API: {error}",
        }

    except httpx.HTTPStatusError as error:
        return {
            "success": False,
            "message": (
                f"REST API returned HTTP "
                f"{error.response.status_code}: "
                f"{error.response.text}"
            ),
        }

@mcp.tool()
def create_subtask_by_number(
    parent_task_number: str,
    short_description: str,
    description: str | None = None,
    priority: TaskPriority = TaskPriority.MEDIUM,
    task_type: TaskType = TaskType.TASK,
    is_important: bool = False,
    is_urgent: bool = False,
    category: str | None = None,
    tags: list[str] | None = None,
) -> dict:
    """
    Create a subtask under an existing task.

    The parent is identified using its human-friendly task number,
    for example 6, 6.1, or 6.1.2.
    """

    try:
        # Step 1: Resolve parent task number to database task_id
        parent_response = httpx.get(
            f"{API_BASE_URL}/tasks/by-number/{parent_task_number}",
            timeout=10.0,
        )

        if parent_response.status_code == 404:
            return {
                "success": False,
                "message": (
                    f"Parent task {parent_task_number} "
                    "was not found"
                ),
            }

        parent_response.raise_for_status()

        parent_result = parent_response.json()
        parent_task = parent_result.get("data")

        if not parent_task:
            return {
                "success": False,
                "message": (
                    f"Parent task {parent_task_number} "
                    "could not be retrieved"
                ),
            }

        parent_task_id = parent_task["task_id"]

        # Step 2: Create the child task
        payload = {
            "parent_task_id": parent_task_id,
            "short_description": short_description,
            "description": description,
            "priority": priority.value,
            "task_type": task_type.value,
            "is_important": is_important,
            "is_urgent": is_urgent,
            "category": category,
            "tags": tags or [],
            "created_by": "Kiran",
        }

        response = httpx.post(
            f"{API_BASE_URL}/tasks",
            json=payload,
            timeout=10.0,
        )

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "message": "Subtask created successfully",
            "parent_task_number": parent_task_number,
            "task": result.get("data"),
        }

    except httpx.RequestError as error:
        return {
            "success": False,
            "message": f"Cannot connect to REST API: {error}",
        }

    except httpx.HTTPStatusError as error:
        return {
            "success": False,
            "message": (
                f"REST API returned HTTP "
                f"{error.response.status_code}: "
                f"{error.response.text}"
            ),
        }

@mcp.tool()
def update_task_by_number(
    task_number: str,
    short_description: str | None = None,
    description: str | None = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    task_type: TaskType | None = None,
    is_important: bool | None = None,
    is_urgent: bool | None = None,
    category: str | None = None,
    tags: list[str] | None = None,
    progress_percentage: int | None = None,
) -> dict:
    """
    Update an existing task using its human-friendly task number.

    Only fields supplied by the caller are changed.
    For example, use this to mark a task completed, change priority,
    update its description, tags, importance, urgency, or progress.
    """

    payload = {
        "short_description": short_description,
        "description": description,
        "status": status.value if status else None,
        "priority": priority.value if priority else None,
        "task_type": task_type.value if task_type else None,
        "is_important": is_important,
        "is_urgent": is_urgent,
        "category": category,
        "tags": tags,
        "progress_percentage": progress_percentage,
    }

    # Critical:
    # Do not send fields that the AI did not specify.
    payload = {
        key: value
        for key, value in payload.items()
        if value is not None
    }

    if not payload:
        return {
            "success": False,
            "message": "No fields were provided to update",
        }

    try:
        response = httpx.put(
            f"{API_BASE_URL}/tasks/by-number/{task_number}",
            json=payload,
            timeout=10.0,
        )

        if response.status_code == 404:
            return {
                "success": False,
                "message": f"Task {task_number} was not found",
            }

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "message": "Task updated successfully",
            "task": result.get("data"),
        }

    except httpx.RequestError as error:
        return {
            "success": False,
            "message": f"Cannot connect to REST API: {error}",
        }

    except httpx.HTTPStatusError as error:
        return {
            "success": False,
            "message": (
                f"REST API returned HTTP "
                f"{error.response.status_code}: "
                f"{error.response.text}"
            ),
        }


@mcp.tool()
def delete_task_by_number(
    task_number: str,
    confirm: bool = False,
) -> dict:
    """
    Permanently delete a task and its complete subtask hierarchy.

    Deletion is allowed only when the task and every task below it
    are in a final status such as completed, cancelled, or closed.

    Set confirm=true only when permanent deletion is intended.
    """

    if not confirm:
        return {
            "success": False,
            "deleted": False,
            "message": (
                "Permanent deletion requires confirm=true. "
                f"Task {task_number} was not deleted."
            ),
        }

    try:
        response = httpx.delete(
            (
                f"{API_BASE_URL}/tasks/by-number/"
                f"{task_number}/hierarchy"
            ),
            timeout=10.0,
        )

        if response.status_code == 404:
            return {
                "success": False,
                "deleted": False,
                "message": f"Task {task_number} was not found",
            }

        if response.status_code == 409:
            result = response.json()

            return {
                "success": False,
                "deleted": False,
                "message": result.get(
                    "message",
                    "Task hierarchy cannot be deleted",
                ),
            }

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "deleted": True,
            "message": "Task hierarchy deleted successfully",
            "result": result.get("data"),
        }

    except httpx.RequestError as error:
        return {
            "success": False,
            "deleted": False,
            "message": f"Cannot connect to REST API: {error}",
        }

    except httpx.HTTPStatusError as error:
        return {
            "success": False,
            "deleted": False,
            "message": (
                f"REST API returned HTTP "
                f"{error.response.status_code}: "
                f"{error.response.text}"
            ),
        }
@mcp.tool()
def add_task_comment_by_number(
    task_number: str,
    message: str,
    created_by: str = "Kiran",
) -> dict:
    """
    Add a comment/activity to a task identified by its task number.

    Use this to record progress, findings, actions performed,
    validation results, or other useful work history on a task.
    """

    payload = {
        "message": message,
        "created_by": created_by,
    }

    try:
        response = httpx.post(
            f"{API_BASE_URL}/tasks/by-number/"
            f"{task_number}/activities",
            json=payload,
            timeout=10,
        )

        if response.status_code == 404:
            return {
                "success": False,
                "message": f"Task {task_number} was not found.",
            }

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "activity": result.get("data"),
        }

    except httpx.HTTPError as error:
        return {
            "success": False,
            "message": str(error),
        }


@mcp.tool()
def get_task_activities_by_number(
    task_number: str,
) -> dict:
    """
    Get the activity/history for a task identified by its task number.

    Use this to understand previous comments, progress, actions,
    findings, and other recorded history before working on a task.
    """

    try:
        response = httpx.get(
            f"{API_BASE_URL}/tasks/by-number/"
            f"{task_number}/activities",
            timeout=10,
        )

        if response.status_code == 404:
            return {
                "success": False,
                "message": f"Task {task_number} was not found.",
            }

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "activities": result.get("data", []),
        }

    except httpx.HTTPError as error:
        return {
            "success": False,
            "message": str(error),
        }

@mcp.tool()
def get_task_dependencies_by_number(
    task_number: str,
) -> dict:
    """
    Get dependency information for a task by task number.

    Use this before starting work on a task to determine
    whether prerequisite tasks are complete and whether
    the task is ready, waiting, delayed, or cancelled.
    """

    try:
        response = httpx.get(
            f"{API_BASE_URL}/tasks/by-number/"
            f"{task_number}/dependencies",
            timeout=10,
        )

        if response.status_code == 404:
            return {
                "success": False,
                "message": (
                    f"Task {task_number} was not found."
                ),
            }

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "dependency_info": result.get("data"),
        }

    except httpx.HTTPError as error:
        return {
            "success": False,
            "message": str(error),
        }

@mcp.tool()
def add_task_dependency_by_number(
    task_number: str,
    depends_on_task_number: str,
    created_by: str = "Kiran",
) -> dict:
    """
    Add a dependency between two tasks.

    The task identified by task_number will depend on
    depends_on_task_number.

    Example:
    task_number="7.2"
    depends_on_task_number="7.1"

    means task 7.2 depends on task 7.1 and should not
    be started until 7.1 is satisfied.
    """

    payload = {
        "depends_on_task_number": depends_on_task_number,
        "created_by": created_by,
    }

    try:
        response = httpx.post(
            f"{API_BASE_URL}/tasks/by-number/"
            f"{task_number}/dependencies",
            json=payload,
            timeout=10,
        )

        if response.status_code == 404:
            result = response.json()

            return {
                "success": False,
                "message": result.get(
                    "message",
                    "Task was not found.",
                ),
            }

        if response.status_code == 409:
            result = response.json()

            return {
                "success": False,
                "message": result.get(
                    "message",
                    "Dependency could not be created.",
                ),
            }

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "dependency": result.get("data"),
        }

    except httpx.HTTPError as error:
        return {
            "success": False,
            "message": str(error),
        }

@mcp.tool()
def delete_task_dependency_by_number(
    task_number: str,
    depends_on_task_number: str,
) -> dict:
    """
    Remove a dependency between two tasks.

    Example:
    task_number="7.2"
    depends_on_task_number="7.1"

    removes the rule that task 7.2 depends on task 7.1.
    """

    try:
        response = httpx.delete(
            f"{API_BASE_URL}/tasks/by-number/"
            f"{task_number}/dependencies/"
            f"{depends_on_task_number}",
            timeout=10,
        )

        if response.status_code == 404:
            result = response.json()

            return {
                "success": False,
                "message": result.get(
                    "message",
                    "Task dependency was not found.",
                ),
            }

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "dependency": result.get("data"),
        }

    except httpx.HTTPError as error:
        return {
            "success": False,
            "message": str(error),
        }
@mcp.tool()
def get_work_from_office_month(
    year: int,
    month: int,
) -> dict:
    """
    Get work-from-office dates and monthly progress.

    Returns the selected WFO dates, number of selected
    days, and monthly target.
    """

    try:
        response = httpx.get(
            f"{API_BASE_URL}/work-from-office/"
            f"{year}/{month}",
            timeout=10,
        )

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "wfo": result,
        }

    except httpx.HTTPError as error:
        return {
            "success": False,
            "message": str(error),
        }

@mcp.tool()
def toggle_work_from_office_date(
    work_date: str,
) -> dict:
    """
    Toggle a work-from-office date.

    work_date must be YYYY-MM-DD.

    If the date is not currently selected, it will be
    selected. If it is already selected, it will be
    removed.
    """

    try:
        response = httpx.post(
            f"{API_BASE_URL}/work-from-office/toggle",
            json={
                "work_date": work_date,
            },
            timeout=10,
        )

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "wfo": result,
        }

    except httpx.HTTPError as error:
        return {
            "success": False,
            "message": str(error),
        }

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8061,
    )