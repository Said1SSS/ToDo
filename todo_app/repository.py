from datetime import datetime
from pathlib import Path
import sqlite3

from todo_app.database import DEFAULT_DB_PATH, get_connection, initialize_database
from todo_app.models import DEFAULT_CATEGORIES, PRIORITIES, Task, TaskDraft, TaskFilters, TaskStats


DATE_FORMAT = "%Y-%m-%d"


class TaskRepository:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        initialize_database(self.db_path)

    def create_task(self, draft: TaskDraft) -> int:
        clean = _clean_draft(draft)
        now = _now()
        with get_connection(self.db_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO tasks (
                    title, description, category, priority, due_date, is_done,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    clean.title,
                    clean.description,
                    clean.category,
                    clean.priority,
                    clean.due_date,
                    now,
                    now,
                ),
            )
            return int(cursor.lastrowid)

    def update_task(self, task_id: int, draft: TaskDraft) -> None:
        clean = _clean_draft(draft)
        with get_connection(self.db_path) as connection:
            connection.execute(
                """
                UPDATE tasks
                   SET title = ?,
                       description = ?,
                       category = ?,
                       priority = ?,
                       due_date = ?,
                       updated_at = ?
                 WHERE id = ?
                """,
                (
                    clean.title,
                    clean.description,
                    clean.category,
                    clean.priority,
                    clean.due_date,
                    _now(),
                    task_id,
                ),
            )

    def delete_task(self, task_id: int) -> None:
        with get_connection(self.db_path) as connection:
            connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

    def set_done(self, task_id: int, is_done: bool) -> None:
        with get_connection(self.db_path) as connection:
            connection.execute(
                "UPDATE tasks SET is_done = ?, updated_at = ? WHERE id = ?",
                (1 if is_done else 0, _now(), task_id),
            )

    def get_task(self, task_id: int) -> Task | None:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
        return _row_to_task(row) if row else None

    def list_tasks(self, filters: TaskFilters | None = None) -> list[Task]:
        filters = filters or TaskFilters()
        query = ["SELECT * FROM tasks"]
        where: list[str] = []
        params: list[object] = []

        if filters.status == "active":
            where.append("is_done = 0")
        elif filters.status == "done":
            where.append("is_done = 1")

        if where:
            query.append("WHERE " + " AND ".join(where))

        query.append(
            """
            ORDER BY
                is_done ASC,
                CASE priority
                    WHEN 'Высокий' THEN 1
                    WHEN 'Средний' THEN 2
                    ELSE 3
                END,
                COALESCE(due_date, '9999-12-31') ASC,
                created_at DESC
            """
        )

        with get_connection(self.db_path) as connection:
            rows = connection.execute(" ".join(query), params).fetchall()
        return [_row_to_task(row) for row in rows]

    def get_categories(self) -> list[str]:
        with get_connection(self.db_path) as connection:
            rows = connection.execute(
                "SELECT DISTINCT category FROM tasks ORDER BY category"
            ).fetchall()

        categories = list(DEFAULT_CATEGORIES)
        for row in rows:
            category = row["category"]
            if category and category not in categories:
                categories.append(category)
        return categories

    def get_stats(self) -> TaskStats:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN is_done = 0 THEN 1 ELSE 0 END) AS active,
                    SUM(CASE WHEN is_done = 1 THEN 1 ELSE 0 END) AS done
                FROM tasks
                """
            ).fetchone()
        return TaskStats(
            total=int(row["total"] or 0),
            active=int(row["active"] or 0),
            done=int(row["done"] or 0),
        )


def _clean_draft(draft: TaskDraft) -> TaskDraft:
    title = draft.title.strip()
    if not title:
        raise ValueError("Введите название задачи.")

    category = draft.category.strip() or "Учеба"
    priority = draft.priority.strip() or "Средний"
    if priority not in PRIORITIES:
        raise ValueError("Выберите корректный приоритет.")

    due_date = draft.due_date.strip() if draft.due_date else None
    if due_date:
        try:
            datetime.strptime(due_date, DATE_FORMAT)
        except ValueError as exc:
            raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД.") from exc

    return TaskDraft(
        title=title,
        description=draft.description.strip(),
        category=category,
        priority=priority,
        due_date=due_date,
    )


def _row_to_task(row: sqlite3.Row) -> Task:
    return Task(
        id=int(row["id"]),
        title=row["title"],
        description=row["description"],
        category=row["category"],
        priority=row["priority"],
        due_date=row["due_date"],
        is_done=bool(row["is_done"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
