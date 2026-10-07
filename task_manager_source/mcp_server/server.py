from mcp.server import MCPServer
from app.config.database import get_database_session
from app.config.dependencies import get_task_service
from app.models.task import Task
from app.models.task import (
    Task,
    TaskCreate,
    TaskPriority,
    TaskType,
)
from app.models.task import (
    Task,
    TaskCreate,
    TaskUpdate,
    TaskPriority,
    TaskStatus,
    TaskType,
)



mcp = MCPServer("Task Manager MCP")


@mcp.tool()
def ping() -> str:
    """Check whether the Task Manager MCP server is running."""
    return "Task Manager MCP is running"

@mcp.tool()
def get_task_by_id(task_id: int) -> dict:
    """Get complete details of a task by task ID."""

    database_generator = get_database_session()
    database = next(database_generator)

    try:
        service = get_task_service(database)

        entity = service.get_by_id(task_id)

        if entity is None:
            return {
                "found": False,
                "message": f"Task ID {task_id} was not found.",
            }

        task = Task.model_validate(entity)

        return {
            "found": True,
            "task": task.model_dump(
                mode="json"
            ),
        }

    finally:
        database_generator.close()

@mcp.tool()
def get_task_by_number(task_number: str) -> dict:
    """Get complete details of a task by its task number, such as 6.2."""

    database_generator = get_database_session()
    database = next(database_generator)

    try:
        service = get_task_service(database)

        entity = service.get_by_task_number(task_number)

        if entity is None:
            return {
                "found": False,
                "message": f"Task number {task_number} was not found.",
            }

        task = Task.model_validate(entity)

        return {
            "found": True,
            "task": task.model_dump(mode="json"),
        }

    finally:
        database_generator.close()

@mcp.tool()
def list_tasks(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    search: str | None = None,
    tag: str | None = None,
    is_important: bool | None = None,
    is_urgent: bool | None = None,
) -> dict:
    
    """List and filter tasks from the Task Manager."""

    

    database_generator = get_database_session()
    database = next(database_generator)

    try:
        service = get_task_service(database)

        

        result = service.get_filtered(
                task_status=status,
                priority=priority,
                task_type=None,
                parent_task_id=None,
                assigned_to=None,
                category=None,
                search=search,
                planned_today=False,
                due_today=False,
                overdue=False,
                page=1,
                page_size=100,
            )
        
        tasks = []

        for task in result.items:

            if (
                is_important is not None
                and task.is_important != is_important
            ):
                continue

            if (
                is_urgent is not None
                and task.is_urgent != is_urgent
            ):
                continue

            if tag is not None:
                task_tags = [
                    value.lower()
                    for value in task.tags
                ]

                print(f"Task {task.task_number} tags: {task_tags} , tag search {tag}")

                if tag.lower() not in task_tags:
                    continue

            tasks.append(
                {
                    "task_id": task.task_id,
                    "task_number": task.task_number,
                    "short_description": task.short_description,
                    "status": task.status.value,
                    "priority": task.priority.value,
                    "parent_task_id": task.parent_task_id,
                    "is_important": task.is_important,
                    "is_urgent": task.is_urgent,
                }
            )

        return {
            "count": len(tasks),
            "tasks": tasks,
        }

    finally:
        database_generator.close()

@mcp.tool()
def create_task(
    short_description: str,
    description: str | None = None,
    priority: TaskPriority = TaskPriority.MEDIUM,
    task_type: TaskType = TaskType.TASK,
    category: str | None = None,
    tags: list[str] | None = None,
    is_important: bool = False,
    is_urgent: bool = False,
    assigned_to: str | None = None,
) -> dict:
    """Create a new top-level task in the Task Manager."""

    database_generator = get_database_session()
    database = next(database_generator)

    try:
        service = get_task_service(database)

        task_create = TaskCreate(
            parent_task_id=0,
            short_description=short_description,
            description=description,
            priority=priority,
            task_type=task_type,
            category=category,
            tags=tags or [],
            is_important=is_important,
            is_urgent=is_urgent,
            assigned_to=assigned_to,
            created_by="Kiran",
        )

        entity = service.create(task_create)

        task = Task.model_validate(entity)

        return {
            "created": True,
            "task": task.model_dump(mode="json"),
        }

    finally:
        database_generator.close()

@mcp.tool()
def create_subtask_by_id(
    parent_task_id: int,
    short_description: str,
    description: str | None = None,
    priority: str = "medium",
    task_type: str = "task",
    category: str | None = None,
    tags: list[str] | None = None,
    is_important: bool = False,
    is_urgent: bool = False,
    assigned_to: str | None = None,
) -> dict:
    """Create a child task under an existing parent task."""

    database_generator = get_database_session()
    database = next(database_generator)

    try:
        service = get_task_service(database)

        # 1. Check that the parent task exists
        parent = service.get_by_id(parent_task_id)

        if parent is None:
            return {
                "created": False,
                "message": (
                    f"Parent task ID {parent_task_id} "
                    "was not found."
                ),
            }

        # 2. Create the child task
        task_create = TaskCreate(
            parent_task_id=parent_task_id,
            short_description=short_description,
            description=description,
            priority=TaskPriority(priority),
            task_type=TaskType(task_type),
            category=category,
            tags=tags or [],
            is_important=is_important,
            is_urgent=is_urgent,
            assigned_to=assigned_to,
            created_by="Kiran",
        )

        entity = service.create(task_create)

        task = Task.model_validate(entity)

        return {
            "created": True,
            "parent": {
                "task_id": parent.task_id,
                "task_number": parent.task_number,
                "short_description": parent.short_description,
            },
            "task": task.model_dump(mode="json"),
        }

    finally:
        database_generator.close()  

@mcp.tool()
def create_subtask_by_number(
    parent_task_number: str,
    short_description: str,
    description: str | None = None,
    priority: TaskPriority = TaskPriority.MEDIUM,
    task_type: TaskType = TaskType.TASK,
    category: str | None = None,
    tags: list[str] | None = None,
    is_important: bool = False,
    is_urgent: bool = False,
    assigned_to: str | None = None,
) -> dict:
    """Create a child task under an existing parent task number."""

    database_generator = get_database_session()
    database = next(database_generator)

    try:
        service = get_task_service(database)

        # Find parent using human-friendly task number
        parent = service.get_by_task_number(
            parent_task_number
        )

        if parent is None:
            return {
                "created": False,
                "message": (
                    f"Parent task number "
                    f"{parent_task_number} was not found."
                ),
            }

        task_create = TaskCreate(
            parent_task_id=parent.task_id,
            short_description=short_description,
            description=description,
            priority=priority,
            task_type=task_type,
            category=category,
            tags=tags or [],
            is_important=is_important,
            is_urgent=is_urgent,
            assigned_to=assigned_to,
            created_by="Kiran",
        )

        entity = service.create(task_create)

        task = Task.model_validate(entity)

        return {
            "created": True,
            "parent": {
                "task_id": parent.task_id,
                "task_number": parent.task_number,
                "short_description": parent.short_description,
            },
            "task": task.model_dump(mode="json"),
        }

    finally:
        database_generator.close()

@mcp.tool()
def update_task_by_number(
    task_number: str,
    short_description: str | None = None,
    description: str | None = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    task_type: TaskType | None = None,
    category: str | None = None,
    tags: list[str] | None = None,
    is_important: bool | None = None,
    is_urgent: bool | None = None,
    assigned_to: str | None = None,
    progress_percentage: int | None = None,
) -> dict:
    """Update an existing task using its task number, such as 6.1.1."""

    print(
    "MCP UPDATE INPUT:",
        {
            "task_number": task_number,
            "short_description": short_description,
            "description": description,
            "status": status,
            "priority": priority,
            "task_type": task_type,
            "category": category,
            "tags": tags,
            "is_important": is_important,
            "is_urgent": is_urgent,
            "assigned_to": assigned_to,
            "progress_percentage": progress_percentage,
        },
    )

    database_generator = get_database_session()
    database = next(database_generator)

    try:
        service = get_task_service(database)

        # Find task using human-friendly task number
        existing = service.get_by_task_number(task_number)

        if existing is None:
            return {
                "updated": False,
                "message": f"Task number {task_number} was not found.",
            }

        # Build only the fields actually supplied
        update_data = {}

        if short_description is not None:
            update_data["short_description"] = short_description

        if description is not None:
            update_data["description"] = description

        if status is not None:
            update_data["status"] = TaskStatus(status)

        if priority is not None:
            update_data["priority"] = TaskPriority(priority)

        if task_type is not None:
            update_data["task_type"] = TaskType(task_type)

        if category is not None:
            update_data["category"] = category

        if tags is not None:
            update_data["tags"] = tags

        if is_important is not None:
            update_data["is_important"] = is_important

        if is_urgent is not None:
            update_data["is_urgent"] = is_urgent

        if assigned_to is not None:
            update_data["assigned_to"] = assigned_to

        if progress_percentage is not None:
            update_data["progress_percentage"] = progress_percentage

        if not update_data:
            return {
                "updated": False,
                "message": "No fields were supplied to update.",
            }

        task_update = TaskUpdate(**update_data)

        entity = service.update(
            existing.task_id,
            task_update,
        )

        task = Task.model_validate(entity)

        return {
            "updated": True,
            "task": task.model_dump(mode="json"),
        }

    finally:
        database_generator.close()

@mcp.tool()
def delete_task_by_number(
    task_number: str,
    confirm: bool = False,
) -> dict:
    """Permanently delete a task hierarchy by task number.

    Deletion is allowed only when the task and all its descendants
    are in a final status: completed, cancelled, or closed.
    Set confirm=true to perform the permanent deletion.
    """

    database_generator = get_database_session()
    database = next(database_generator)

    try:
        service = get_task_service(database)

        task = service.get_by_task_number(task_number)

        if task is None:
            return {
                "deleted": False,
                "message": f"Task number {task_number} was not found.",
            }

        if not confirm:
            return {
                "deleted": False,
                "confirmation_required": True,
                "message": (
                    f"Permanent deletion of task {task_number} "
                    "requires confirm=true."
                ),
            }

        try:
            result = service.delete_hierarchy(
                task_id=task.task_id,
                deleted_by="Kiran",
            )

        except ValueError as exc:
            return {
                "deleted": False,
                "message": str(exc),
            }

        return {
            "deleted": True,
            **result,
        }

    finally:
        database_generator.close()

        
if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8060,
    )