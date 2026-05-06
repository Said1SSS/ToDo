from dataclasses import dataclass


PRIORITIES = ("Низкий", "Средний", "Высокий")
DEFAULT_CATEGORIES = ("Учеба", "Дом", "Работа", "Личное")


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    description: str
    category: str
    priority: str
    due_date: str | None
    is_done: bool
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class TaskDraft:
    title: str
    description: str = ""
    category: str = "Учеба"
    priority: str = "Средний"
    due_date: str | None = None


@dataclass(frozen=True)
class TaskFilters:
    status: str = "all"


@dataclass(frozen=True)
class TaskStats:
    total: int
    active: int
    done: int
