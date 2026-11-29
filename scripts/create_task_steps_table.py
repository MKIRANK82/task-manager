import sqlite3
from pathlib import Path


DB_PATH = Path("task.db")


def main():

    if not DB_PATH.exists():
        print(
            f"Database not found: "
            f"{DB_PATH.resolve()}"
        )
        return

    connection = sqlite3.connect(DB_PATH)

    try:
        cursor = connection.cursor()

        # Check whether table already exists
        cursor.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'task_steps'
            """
        )

        if cursor.fetchone():
            print(
                "task_steps table already exists. "
                "No change required."
            )
            return

        # Create task_steps table
        cursor.execute(
            """
            CREATE TABLE task_steps (
                step_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                task_id INTEGER
                    NOT NULL,

                description VARCHAR(500)
                    NOT NULL,

                is_completed BOOLEAN
                    NOT NULL DEFAULT 0,

                sort_order INTEGER
                    NOT NULL DEFAULT 0,

                created_at DATETIME
                    NOT NULL,

                completed_at DATETIME,

                completed_by VARCHAR(100),

                FOREIGN KEY (task_id)
                    REFERENCES tasks(task_id)
                    ON DELETE CASCADE
            )
            """
        )

        # Index because we will frequently fetch
        # all steps belonging to a task.
        cursor.execute(
            """
            CREATE INDEX
            ix_task_steps_task_id
            ON task_steps(task_id)
            """
        )

        connection.commit()

        print(
            "task_steps table created successfully."
        )

        # Verify
        cursor.execute(
            "PRAGMA table_info(task_steps)"
        )

        print("\nColumns:")

        for row in cursor.fetchall():
            print(
                f"  {row[1]} - {row[2]}"
            )

    finally:
        connection.close()


if __name__ == "__main__":
    main()