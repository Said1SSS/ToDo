from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from todo_app.models import TaskDraft, TaskFilters
from todo_app.repository import TaskRepository


class TaskRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "tasks.db"
        self.repository = TaskRepository(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_creates_database_and_task(self) -> None:
        task_id = self.repository.create_task(
            TaskDraft(
                title="Подготовить доклад",
                description="Слайды по информатике",
                category="Колледж",
                priority="Высокий",
                due_date="2026-05-20",
            )
        )

        task = self.repository.get_task(task_id)

        self.assertTrue(self.db_path.exists())
        self.assertIsNotNone(task)
        self.assertEqual(task.title, "Подготовить доклад")
        self.assertEqual(task.category, "Колледж")
        self.assertFalse(task.is_done)

    def test_updates_toggles_and_deletes_task(self) -> None:
        task_id = self.repository.create_task(TaskDraft(title="Черновик"))

        self.repository.update_task(
            task_id,
            TaskDraft(
                title="Сдать практику",
                description="Проверить оформление",
                category="Учеба",
                priority="Средний",
            ),
        )
        self.repository.set_done(task_id, True)

        task = self.repository.get_task(task_id)
        self.assertEqual(task.title, "Сдать практику")
        self.assertTrue(task.is_done)

        self.repository.delete_task(task_id)
        self.assertIsNone(self.repository.get_task(task_id))

    def test_filters_and_statistics(self) -> None:
        self.repository.create_task(
            TaskDraft(title="Лабораторная", category="Колледж", priority="Высокий")
        )
        done_id = self.repository.create_task(
            TaskDraft(title="Купить тетрадь", category="Личное", priority="Низкий")
        )
        self.repository.set_done(done_id, True)

        active = self.repository.list_tasks(TaskFilters(status="active"))
        done = self.repository.list_tasks(TaskFilters(status="done"))
        stats = self.repository.get_stats()

        self.assertEqual(len(active), 1)
        self.assertEqual(len(done), 1)
        self.assertEqual(stats.total, 2)
        self.assertEqual(stats.active, 1)
        self.assertEqual(stats.done, 1)

    def test_validation_rejects_bad_input(self) -> None:
        with self.assertRaises(ValueError):
            self.repository.create_task(TaskDraft(title="   "))

        with self.assertRaises(ValueError):
            self.repository.create_task(
                TaskDraft(title="Задача", due_date="20.05.2026")
            )

        with self.assertRaises(ValueError):
            self.repository.create_task(
                TaskDraft(title="Задача", priority="Срочно")
            )


if __name__ == "__main__":
    unittest.main()
