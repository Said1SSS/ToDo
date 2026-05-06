from datetime import date
import tkinter as tk
from tkinter import messagebox, ttk

from todo_app.models import PRIORITIES, Task, TaskDraft, TaskFilters
from todo_app.repository import TaskRepository


COLORS = {
    "background": "#f5f7fb",
    "sidebar": "#eaf0f7",
    "card": "#ffffff",
    "line": "#d9e2ee",
    "text": "#203040",
    "muted": "#6d7b8a",
    "accent": "#2f80ed",
    "accent_dark": "#1f5fb7",
    "success": "#27ae60",
    "danger": "#d64545",
    "warning": "#f2c94c",
}


STATUS_OPTIONS = (
    ("all", "Все задачи"),
    ("active", "Активные"),
    ("done", "Выполненные"),
)


class TodoApp:
    def __init__(self, root: tk.Tk, repository: TaskRepository | None = None) -> None:
        self.root = root
        self.repository = repository or TaskRepository()

        self.status_var = tk.StringVar(value="all")
        self.title_var = tk.StringVar()
        self.category_var = tk.StringVar(value="Учеба")
        self.priority_var = tk.StringVar(value="Средний")
        self.due_date_var = tk.StringVar()
        self.selected_task_id: int | None = None

        self.stats_labels: dict[str, tk.Label] = {}
        self.form_title_label: tk.Label | None = None
        self.save_button: ttk.Button | None = None
        self.category_input: ttk.Combobox | None = None
        self.task_rows_frame: tk.Frame | None = None
        self.description_text: tk.Text | None = None

        self._configure_root()
        self._configure_styles()
        self._build_layout()
        self.refresh()

    def _configure_root(self) -> None:
        self.root.title("TODO")
        self.root.geometry("1080x680")
        self.root.minsize(960, 600)
        self.root.configure(bg=COLORS["background"])

    def _configure_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Accent.TButton",
            background=COLORS["accent"],
            foreground="#ffffff",
            borderwidth=0,
            padding=(14, 8),
            font=("Arial", 10, "bold"),
        )
        style.map(
            "Accent.TButton",
            background=[("active", COLORS["accent_dark"]), ("pressed", COLORS["accent_dark"])],
        )
        style.configure("Soft.TButton", padding=(12, 7), font=("Arial", 10))
        style.configure("TCombobox", padding=6)

    def _build_layout(self) -> None:
        shell = tk.Frame(self.root, bg=COLORS["background"])
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, width=250, bg=COLORS["sidebar"], padx=18, pady=22)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        content = tk.Frame(shell, bg=COLORS["background"], padx=22, pady=20)
        content.pack(side="left", fill="both", expand=True)

        self._build_sidebar(sidebar)
        self._build_header(content)
        self._build_workspace(content)

    def _build_sidebar(self, parent: tk.Frame) -> None:
        tk.Label(
            parent,
            text="TODO",
            bg=COLORS["sidebar"],
            fg=COLORS["text"],
            font=("Arial", 22, "bold"),
        ).pack(anchor="w")

        self._sidebar_title(parent, "Статус")
        for value, label in STATUS_OPTIONS:
            tk.Radiobutton(
                parent,
                text=label,
                value=value,
                variable=self.status_var,
                bg=COLORS["sidebar"],
                fg=COLORS["text"],
                selectcolor=COLORS["card"],
                activebackground=COLORS["sidebar"],
                font=("Arial", 10),
                command=self.refresh,
            ).pack(anchor="w", pady=3)

    def _build_header(self, parent: tk.Frame) -> None:
        header = tk.Frame(parent, bg=COLORS["background"])
        header.pack(fill="x")

        title_block = tk.Frame(header, bg=COLORS["background"])
        title_block.pack(side="left", fill="x", expand=True)

        tk.Label(
            title_block,
            text="Мои задачи",
            bg=COLORS["background"],
            fg=COLORS["text"],
            font=("Arial", 24, "bold"),
        ).pack(anchor="w")

        stats = tk.Frame(header, bg=COLORS["background"])
        stats.pack(side="right")
        for key, caption in (("total", "Всего"), ("active", "Активные"), ("done", "Готово")):
            card = tk.Frame(
                stats,
                bg=COLORS["card"],
                padx=16,
                pady=10,
                highlightthickness=1,
                highlightbackground=COLORS["line"],
            )
            card.pack(side="left", padx=(10, 0))
            value = tk.Label(
                card,
                text="0",
                bg=COLORS["card"],
                fg=COLORS["accent"],
                font=("Arial", 18, "bold"),
                width=4,
            )
            value.pack()
            tk.Label(
                card,
                text=caption,
                bg=COLORS["card"],
                fg=COLORS["muted"],
                font=("Arial", 9),
            ).pack()
            self.stats_labels[key] = value

    def _build_workspace(self, parent: tk.Frame) -> None:
        workspace = tk.Frame(parent, bg=COLORS["background"])
        workspace.pack(fill="both", expand=True, pady=(20, 0))

        form_card = tk.Frame(
            workspace,
            width=320,
            bg=COLORS["card"],
            padx=18,
            pady=18,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
        )
        form_card.pack(side="left", fill="y")
        form_card.pack_propagate(False)

        list_card = tk.Frame(
            workspace,
            bg=COLORS["card"],
            padx=16,
            pady=16,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
        )
        list_card.pack(side="left", fill="both", expand=True, padx=(18, 0))

        self._build_form(form_card)
        self._build_task_list(list_card)

    def _build_form(self, parent: tk.Frame) -> None:
        self.form_title_label = tk.Label(
            parent,
            text="Новая задача",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=("Arial", 18, "bold"),
        )
        self.form_title_label.pack(anchor="w")

        self._field_label(parent, "Название")
        ttk.Entry(parent, textvariable=self.title_var).pack(fill="x")

        self._field_label(parent, "Описание")
        self.description_text = tk.Text(
            parent,
            height=5,
            wrap="word",
            bg="#fbfcff",
            fg=COLORS["text"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            padx=8,
            pady=8,
            font=("Arial", 10),
        )
        self.description_text.pack(fill="x")

        self._field_label(parent, "Категория")
        self.category_input = ttk.Combobox(
            parent,
            textvariable=self.category_var,
            values=(),
        )
        self.category_input.pack(fill="x")

        self._field_label(parent, "Приоритет")
        ttk.Combobox(
            parent,
            textvariable=self.priority_var,
            state="readonly",
            values=PRIORITIES,
        ).pack(fill="x")

        self._field_label(parent, "Дедлайн")
        ttk.Entry(parent, textvariable=self.due_date_var).pack(fill="x")
        tk.Label(
            parent,
            text="Формат: 2026-05-20",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=("Arial", 9),
        ).pack(anchor="w", pady=(4, 14))

        self.save_button = ttk.Button(
            parent,
            text="Сохранить задачу",
            style="Accent.TButton",
            command=self._save_task,
        )
        self.save_button.pack(fill="x")
        ttk.Button(parent, text="Очистить форму", style="Soft.TButton", command=self._clear_form).pack(fill="x", pady=(8, 0))

    def _build_task_list(self, parent: tk.Frame) -> None:
        top = tk.Frame(parent, bg=COLORS["card"])
        top.pack(fill="x")
        tk.Label(
            top,
            text="Список задач",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=("Arial", 18, "bold"),
        ).pack(side="left")

        canvas = tk.Canvas(parent, bg=COLORS["card"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        self.task_rows_frame = tk.Frame(canvas, bg=COLORS["card"])

        window_id = canvas.create_window((0, 0), window=self.task_rows_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        def resize_inner(event: tk.Event) -> None:
            canvas.itemconfigure(window_id, width=event.width)

        def update_scroll_region(_: tk.Event) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        canvas.bind("<Configure>", resize_inner)
        self.task_rows_frame.bind("<Configure>", update_scroll_region)

        canvas.pack(side="left", fill="both", expand=True, pady=(14, 0))
        scrollbar.pack(side="right", fill="y", pady=(14, 0))

    def refresh(self) -> None:
        self._refresh_categories()
        self._refresh_stats()
        self._refresh_task_rows()

    def _refresh_categories(self) -> None:
        categories = self.repository.get_categories()
        if self.category_input:
            self.category_input.configure(values=categories)

    def _refresh_stats(self) -> None:
        stats = self.repository.get_stats()
        self.stats_labels["total"].configure(text=str(stats.total))
        self.stats_labels["active"].configure(text=str(stats.active))
        self.stats_labels["done"].configure(text=str(stats.done))

    def _refresh_task_rows(self) -> None:
        if not self.task_rows_frame:
            return
        for child in self.task_rows_frame.winfo_children():
            child.destroy()

        tasks = self.repository.list_tasks(self._current_filters())
        if not tasks:
            self._empty_state()
            return

        for task in tasks:
            self._task_row(task)

    def _current_filters(self) -> TaskFilters:
        return TaskFilters(
            status=self.status_var.get(),
        )

    def _task_row(self, task: Task) -> None:
        if not self.task_rows_frame:
            return

        row_bg = "#f9fbff" if not task.is_done else "#eef6f0"
        row = tk.Frame(
            self.task_rows_frame,
            bg=row_bg,
            padx=0,
            pady=12,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
        )
        row.pack(fill="x", pady=(0, 10))

        tk.Frame(row, bg=self._priority_color(task.priority), width=6).pack(
            side="left",
            fill="y",
            padx=(0, 14),
        )

        left = tk.Frame(row, bg=row_bg)
        left.pack(side="left", fill="x", expand=True)

        title_text = f"{'✓ ' if task.is_done else ''}{task.title}"
        tk.Label(
            left,
            text=title_text,
            bg=row_bg,
            fg=COLORS["text"] if not task.is_done else COLORS["muted"],
            font=("Arial", 13, "bold"),
            anchor="w",
        ).pack(anchor="w")

        meta_row = tk.Frame(left, bg=row_bg)
        meta_row.pack(anchor="w", pady=(5, 0))

        tk.Label(
            meta_row,
            text=task.priority,
            bg=self._priority_color(task.priority),
            fg="#ffffff",
            font=("Arial", 8, "bold"),
            padx=7,
            pady=2,
        ).pack(side="left")

        meta = task.category
        deadline = self._deadline_text(task)
        if deadline:
            meta += f" • {deadline}"
        tk.Label(
            meta_row,
            text=meta,
            bg=row_bg,
            fg=COLORS["muted"],
            font=("Arial", 9),
        ).pack(side="left", padx=(8, 0))

        if task.description:
            tk.Label(
                left,
                text=task.description,
                bg=row_bg,
                fg=COLORS["text"],
                font=("Arial", 10),
                wraplength=470,
                justify="left",
            ).pack(anchor="w", pady=(8, 0))

        actions = tk.Frame(row, bg=row_bg)
        actions.pack(side="right", padx=(12, 14))
        done_text = "↺ Вернуть" if task.is_done else "✓ Готово"
        ttk.Button(
            actions,
            text=done_text,
            style="Soft.TButton",
            command=lambda task_id=task.id, done=not task.is_done: self._toggle_done(task_id, done),
        ).pack(pady=2, fill="x")
        ttk.Button(
            actions,
            text="✎ Изменить",
            style="Soft.TButton",
            command=lambda task_id=task.id: self._edit_task(task_id),
        ).pack(pady=2, fill="x")
        ttk.Button(
            actions,
            text="× Удалить",
            style="Soft.TButton",
            command=lambda task_id=task.id: self._delete_task(task_id),
        ).pack(pady=2, fill="x")

    def _empty_state(self) -> None:
        if not self.task_rows_frame:
            return
        box = tk.Frame(self.task_rows_frame, bg="#f9fbff", padx=20, pady=34)
        box.pack(fill="x")
        tk.Label(
            box,
            text="Задач пока нет",
            bg="#f9fbff",
            fg=COLORS["text"],
            font=("Arial", 15, "bold"),
        ).pack()
        tk.Label(
            box,
            text="Добавь первую учебную задачу через форму слева.",
            bg="#f9fbff",
            fg=COLORS["muted"],
            font=("Arial", 10),
        ).pack(pady=(6, 0))

    def _field_label(self, parent: tk.Frame, text: str) -> None:
        tk.Label(
            parent,
            text=text,
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=("Arial", 10, "bold"),
        ).pack(anchor="w", pady=(14, 5))

    def _sidebar_title(self, parent: tk.Frame, text: str) -> None:
        tk.Label(
            parent,
            text=text.upper(),
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            font=("Arial", 9, "bold"),
        ).pack(anchor="w", pady=(14, 6))

    def _clear_form(self) -> None:
        self.selected_task_id = None
        self.title_var.set("")
        self.category_var.set("Учеба")
        self.priority_var.set("Средний")
        self.due_date_var.set("")
        if self.description_text:
            self.description_text.delete("1.0", "end")
        if self.form_title_label:
            self.form_title_label.configure(text="Новая задача")
        if self.save_button:
            self.save_button.configure(text="Сохранить задачу")

    def _save_task(self) -> None:
        try:
            draft = TaskDraft(
                title=self.title_var.get(),
                description=self._description(),
                category=self.category_var.get(),
                priority=self.priority_var.get(),
                due_date=self.due_date_var.get() or None,
            )
            if self.selected_task_id is None:
                self.repository.create_task(draft)
            else:
                self.repository.update_task(self.selected_task_id, draft)
        except ValueError as exc:
            messagebox.showwarning("Проверьте данные", str(exc))
            return

        self._clear_form()
        self.refresh()

    def _toggle_done(self, task_id: int, is_done: bool) -> None:
        self.repository.set_done(task_id, is_done)
        self.refresh()

    def _delete_task(self, task_id: int) -> None:
        if not messagebox.askyesno("Удалить задачу", "Удалить выбранную задачу?"):
            return
        self.repository.delete_task(task_id)
        if self.selected_task_id == task_id:
            self._clear_form()
        self.refresh()

    def _edit_task(self, task_id: int) -> None:
        task = self.repository.get_task(task_id)
        if task is None:
            messagebox.showwarning("Задача не найдена", "Эта задача уже удалена.")
            self.refresh()
            return

        self.selected_task_id = task.id
        self.title_var.set(task.title)
        self.category_var.set(task.category)
        self.priority_var.set(task.priority)
        self.due_date_var.set(task.due_date or "")
        if self.description_text:
            self.description_text.delete("1.0", "end")
            self.description_text.insert("1.0", task.description)
        if self.form_title_label:
            self.form_title_label.configure(text="Редактирование")
        if self.save_button:
            self.save_button.configure(text="Сохранить изменения")

    def _description(self) -> str:
        if not self.description_text:
            return ""
        return self.description_text.get("1.0", "end").strip()

    def _deadline_text(self, task: Task) -> str:
        if not task.due_date:
            return ""
        try:
            due = date.fromisoformat(task.due_date)
        except ValueError:
            return f"до {task.due_date}"

        if task.is_done:
            return f"до {task.due_date}"

        days_left = (due - date.today()).days
        if days_left < 0:
            return f"просрочено: {task.due_date}"
        if days_left == 0:
            return "сегодня"
        if days_left == 1:
            return "завтра"
        return f"до {task.due_date}"

    def _priority_color(self, priority: str) -> str:
        if priority == "Высокий":
            return COLORS["danger"]
        if priority == "Средний":
            return COLORS["accent"]
        return COLORS["success"]


def run_app() -> None:
    root = tk.Tk()
    TodoApp(root)
    root.mainloop()
