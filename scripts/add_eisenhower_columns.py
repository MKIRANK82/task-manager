import sqlite3
from pathlib import Path


DB_PATH = Path("task.db")


def column_exists(
    connection: sqlite3.Connection,
    column_name: str,
) -> bool:
    columns = connection.execute(
        "PRAGMA table_info(tasks)"
    ).fetchall()

    return any(
        column[1] == column_name
        for column in columns
    )


def main() -> None:
    connection = sqlite3.connect(DB_PATH)

    try:
        if not column_exists(
            connection,
            "is_important",
        ):
            connection.execute(
                """
                ALTER TABLE tasks
                ADD COLUMN is_important
                BOOLEAN NOT NULL DEFAULT 0
                """
            )
            print("is_important column added.")
        else:
            print("is_important already exists.")

        if not column_exists(
            connection,
            "is_urgent",
        ):
            connection.execute(
                """
                ALTER TABLE tasks
                ADD COLUMN is_urgent
                BOOLEAN NOT NULL DEFAULT 0
                """
            )
            print("is_urgent column added.")
        else:
            print("is_urgent already exists.")

        connection.commit()

        counts = connection.execute(
            """
            SELECT
                COUNT(*),
                SUM(is_important),
                SUM(is_urgent)
            FROM tasks
            """
        ).fetchone()

        print()
        print(f"Total tasks: {counts[0]}")
        print(f"Important tasks: {counts[1] or 0}")
        print(f"Urgent tasks: {counts[2] or 0}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()