import customtkinter as ctk


class TasksView(ctk.CTkFrame):
    """Widok zakładki 'Zadania' z tablicą kolumnową (Kanban)."""

    STATUSES = ["Do zrobienia", "W trakcie", "Zrobione"]

    def __init__(self, master, db=None, **kwargs):
        super().__init__(master, **kwargs)
        self.db = db

        self.column_scroll_frames = {}
        self.column_count_labels = {}

        self._create_top_bar()
        self._create_columns()

        # Wczytanie zadań z bazy danych przy uruchomieniu
        if self.db:
            self.load_tasks()

    def _create_top_bar(self) -> None:
        """Tworzy górny pasek z polem tekstowym i przyciskiem dodawania zadania."""
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.pack(fill="x", padx=20, pady=(15, 10))

        # Pole tekstowe na nazwę zadania
        self.task_entry = ctk.CTkEntry(
            top_frame,
            placeholder_text="Wpisz nazwę nowego zadania...",
            height=42,
            font=ctk.CTkFont(size=14)
        )
        self.task_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.task_entry.bind("<Return>", self.add_task)

        # Przycisk "Dodaj zadanie"
        self.add_button = ctk.CTkButton(
            top_frame,
            text="Dodaj zadanie",
            command=self.add_task,
            height=42,
            width=150,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.add_button.pack(side="right")

    def _create_columns(self) -> None:
        """Tworzy 3 kolumny na zadania: 'Do zrobienia', 'W trakcie', 'Zrobione'."""
        columns_container = ctk.CTkFrame(self, fg_color="transparent")
        columns_container.pack(fill="both", expand=True, padx=20, pady=(0, 15))

        # Konfiguracja 3 równych kolumn
        for i in range(len(self.STATUSES)):
            columns_container.grid_columnconfigure(i, weight=1, uniform="columns")
        columns_container.grid_rowconfigure(0, weight=1)

        # Kolory nagłówków dla poszczególnych statusów
        status_colors = {
            "Do zrobienia": ("#3b8ed0", "#1f538d"),
            "W trakcie": ("#e59866", "#d35400"),
            "Zrobione": ("#52be80", "#27ae60"),
        }

        for idx, status in enumerate(self.STATUSES):
            # Główna ramka danej kolumny
            col_frame = ctk.CTkFrame(columns_container, corner_radius=10)
            col_frame.grid(row=0, column=idx, sticky="nsew", padx=6, pady=5)

            # Nagłówek kolumny
            header_frame = ctk.CTkFrame(
                col_frame,
                fg_color=status_colors.get(status, ("#2b2b2b", "#2b2b2b")),
                corner_radius=8,
                height=45
            )
            header_frame.pack(fill="x", padx=8, pady=8)
            header_frame.pack_propagate(False)

            title_label = ctk.CTkLabel(
                header_frame,
                text=status,
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="#ffffff"
            )
            title_label.pack(side="left", padx=12, pady=8)

            count_label = ctk.CTkLabel(
                header_frame,
                text="(0)",
                font=ctk.CTkFont(size=13),
                text_color="#e0e0e0"
            )
            count_label.pack(side="right", padx=12, pady=8)
            self.column_count_labels[status] = count_label

            # Obszar przewijany na karty zadań
            scroll_frame = ctk.CTkScrollableFrame(
                col_frame,
                fg_color="transparent",
                corner_radius=6
            )
            scroll_frame.pack(fill="both", expand=True, padx=6, pady=(0, 8))
            self.column_scroll_frames[status] = scroll_frame

    def add_task(self, event=None) -> None:
        """Dodaje nowe zadanie do bazy danych i odświeża widok."""
        title = self.task_entry.get().strip()
        if not title:
            return

        if self.db:
            # Nowe zadanie trafia domyślnie ze statusem "Do zrobienia"
            self.db.add_task(title=title, status="Do zrobienia")
            self.task_entry.delete(0, "end")
            self.load_tasks()

    def move_task(self, task_id: int, current_status: str, delta: int) -> None:
        """Przesuwa zadanie o jedną kolumnę w lewo (delta=-1) lub w prawo (delta=1)."""
        if current_status not in self.STATUSES:
            return

        current_idx = self.STATUSES.index(current_status)
        new_idx = current_idx + delta

        if 0 <= new_idx < len(self.STATUSES):
            new_status = self.STATUSES[new_idx]
            if self.db:
                self.db.update_task_status(task_id, new_status)
                self.load_tasks()

    def confirm_delete_task(self, task_id: int, task_title: str) -> None:
        """Wyświetla okno popup z prośbą o potwierdzenie usunięcia zadania."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Potwierdzenie usunięcia")
        dialog.geometry("420x180")
        dialog.resizable(False, False)

        # Ustawienie okna jako modalne
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        # Wyśrodkowanie okna względem okna głównego
        dialog.update_idletasks()
        parent = self.winfo_toplevel()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - 210
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 90
        dialog.geometry(f"+{max(0, x)}+{max(0, y)}")

        # Etykieta z pytaniem
        truncated_title = (task_title[:45] + "...") if len(task_title) > 45 else task_title
        msg_label = ctk.CTkLabel(
            dialog,
            text=f"Czy na pewno chcesz usunąć zadanie:\n\"{truncated_title}\"?",
            font=ctk.CTkFont(size=14),
            wraplength=380,
            justify="center"
        )
        msg_label.pack(pady=(25, 20), padx=20)

        # Przyciski akcji
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=30, pady=(0, 15))

        def on_confirm():
            dialog.destroy()
            if self.db:
                self.db.delete_task(task_id)
                self.load_tasks()

        def on_cancel():
            dialog.destroy()

        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Anuluj",
            command=on_cancel,
            width=120,
            fg_color="gray40",
            hover_color="gray50"
        )
        cancel_btn.pack(side="left", expand=True, padx=10)

        confirm_btn = ctk.CTkButton(
            btn_frame,
            text="Usuń",
            command=on_confirm,
            width=120,
            fg_color="#c0392b",
            hover_color="#e74c3c"
        )
        confirm_btn.pack(side="right", expand=True, padx=10)

    def load_tasks(self) -> None:
        """Wczytuje zadania z bazy danych i umieszcza je w odpowiednich kolumnach."""
        if not self.db:
            return

        # Czyszczenie dotychczas wyświetlanych kart zadań
        for scroll_frame in self.column_scroll_frames.values():
            for child in scroll_frame.winfo_children():
                child.destroy()

        tasks = self.db.get_tasks()

        # Liczniki zadań dla poszczególnych kolumn
        counts = {status: 0 for status in self.STATUSES}

        for task in tasks:
            status = task["status"]
            if status not in self.column_scroll_frames:
                status = "Do zrobienia"

            col_idx = self.STATUSES.index(status)
            counts[status] += 1
            self._render_task_card(self.column_scroll_frames[status], task, status, col_idx)

        # Aktualizacja liczników w nagłówkach
        for status, count in counts.items():
            if status in self.column_count_labels:
                self.column_count_labels[status].configure(text=f"({count})")

    def _render_task_card(
        self,
        parent_frame: ctk.CTkScrollableFrame,
        task,
        status: str,
        col_idx: int
    ) -> None:
        """Renderuje pojedynczą kartę zadania wraz z przyciskami akcji."""
        card = ctk.CTkFrame(
            parent_frame,
            corner_radius=8,
            border_width=1,
            border_color=("gray75", "gray30")
        )
        card.pack(fill="x", pady=5, padx=2)

        # Treść zadania
        task_label = ctk.CTkLabel(
            card,
            text=task["title"],
            font=ctk.CTkFont(size=13),
            wraplength=310,
            justify="left",
            anchor="w"
        )
        task_label.pack(fill="x", padx=12, pady=(10, 8))

        # Pasek przycisków akcji
        actions_frame = ctk.CTkFrame(card, fg_color="transparent")
        actions_frame.pack(fill="x", padx=10, pady=(0, 8))

        # Przycisk: przesuń w lewo (wyłączony w skrajnie lewej kolumnie)
        is_left_disabled = (col_idx == 0)
        left_btn = ctk.CTkButton(
            actions_frame,
            text="←",
            width=36,
            height=28,
            font=ctk.CTkFont(size=14, weight="bold"),
            state="disabled" if is_left_disabled else "normal",
            command=lambda t_id=task["id"], s=status: self.move_task(t_id, s, -1)
        )
        left_btn.pack(side="left")

        # Przycisk: przesuń w prawo (wyłączony w skrajnie prawej kolumnie)
        is_right_disabled = (col_idx == len(self.STATUSES) - 1)
        right_btn = ctk.CTkButton(
            actions_frame,
            text="→",
            width=36,
            height=28,
            font=ctk.CTkFont(size=14, weight="bold"),
            state="disabled" if is_right_disabled else "normal",
            command=lambda t_id=task["id"], s=status: self.move_task(t_id, s, 1)
        )
        right_btn.pack(side="right")

        # Przycisk: usuń zadanie (z ikoną ✕)
        delete_btn = ctk.CTkButton(
            actions_frame,
            text="✕",
            width=36,
            height=28,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#992d22",
            hover_color="#c0392b",
            command=lambda t_id=task["id"], title=task["title"]: self.confirm_delete_task(t_id, title)
        )
        delete_btn.pack(side="right", padx=(0, 8))
