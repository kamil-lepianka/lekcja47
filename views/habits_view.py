from datetime import date
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk


class HabitsView(ctk.CTkFrame):
    """Widok zakładki 'Nawyki' z listą odhaczania, statystykami passy i poziomym wykresem."""

    def __init__(self, master, db=None, **kwargs):
        super().__init__(master, **kwargs)
        self.db = db
        self.current_habits = []
        self.checkbox_vars = {}

        self._setup_style()
        self._create_top_bar()
        self._create_main_content()

        # Wczytanie nawyków z bazy danych
        if self.db:
            self.load_habits()

    def _setup_style(self) -> None:
        """Konfiguruje styl dla ttk.Checkbutton, aby pasował do ciemnego motywu."""
        style = ttk.Style()
        style.configure(
            "Habit.TCheckbutton",
            background="#2b2b2b",
            foreground="#ffffff",
            font=("Segoe UI", 12, "bold")
        )
        style.map(
            "Habit.TCheckbutton",
            background=[("active", "#2b2b2b"), ("selected", "#2b2b2b")],
            foreground=[("active", "#ffffff"), ("selected", "#ffffff")]
        )

    def _create_top_bar(self) -> None:
        """Tworzy górny pasek do dodawania nowego nawyku."""
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.pack(fill="x", padx=20, pady=(15, 10))

        # Pole tekstowe na nazwę nawyku
        self.habit_entry = ctk.CTkEntry(
            top_frame,
            placeholder_text="Wpisz nazwę nowego nawyku...",
            height=42,
            font=ctk.CTkFont(size=14)
        )
        self.habit_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.habit_entry.bind("<Return>", self.add_habit)

        # Przycisk "Dodaj nawyk"
        self.add_button = ctk.CTkButton(
            top_frame,
            text="Dodaj nawyk",
            command=self.add_habit,
            height=42,
            width=150,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.add_button.pack(side="right")

    def _create_main_content(self) -> None:
        """Tworzy podział na listę nawyków (góra) i poziomy wykres podsumowujący (dół)."""
        # Główny kontener z siatką
        self.grid_rowconfigure(0, weight=3)  # Lista nawyków
        self.grid_rowconfigure(1, weight=2)  # Wykres
        self.grid_columnconfigure(0, weight=1)

        # Kontener listy nawyków
        self.habits_frame = ctk.CTkFrame(self, corner_radius=10)
        self.habits_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # Nagłówek sekcji listy
        list_header = ctk.CTkFrame(self.habits_frame, fg_color="#1f538d", corner_radius=8, height=40)
        list_header.pack(fill="x", padx=10, pady=10)
        list_header.pack_propagate(False)

        header_label = ctk.CTkLabel(
            list_header,
            text="Lista nawyków — odhacz dzisiejsze wykonanie",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#ffffff"
        )
        header_label.pack(side="left", padx=12, pady=6)

        # Przewijana lista nawyków
        self.scroll_habits = ctk.CTkScrollableFrame(self.habits_frame, fg_color="transparent")
        self.scroll_habits.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Sekcja dolna: Poziomy wykres passy
        self.chart_container = ctk.CTkFrame(self, corner_radius=10, height=240)
        self.chart_container.pack(fill="x", padx=20, pady=(0, 15))

        chart_header = ctk.CTkFrame(self.chart_container, fg_color="#2b2b2b", corner_radius=8, height=36)
        chart_header.pack(fill="x", padx=10, pady=(10, 5))
        chart_header.pack_propagate(False)

        chart_label = ctk.CTkLabel(
            chart_header,
            text="Podsumowanie passy nawyków (w dniach)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#ffffff"
        )
        chart_label.pack(side="left", padx=12, pady=6)

        # Płótno Canvas do rysowania wykresu poziomego
        self.canvas = tk.Canvas(
            self.chart_container,
            bg="#1e1e1e",
            highlightthickness=0,
            height=180
        )
        self.canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.canvas.bind("<Configure>", lambda event: self._draw_chart())

    def add_habit(self, event=None) -> None:
        """Dodaje nowy nawyk i odświeża listę oraz wykres."""
        name = self.habit_entry.get().strip()
        if not name:
            return

        if self.db:
            self.db.add_habit(name)
            self.habit_entry.delete(0, "end")
            self.load_habits()

    def toggle_habit(self, habit_id: int, var: tk.BooleanVar) -> None:
        """Obsługuje zaznaczenie / odznaczenie checkboxa na dzień dzisiejszy."""
        is_completed = var.get()
        today_str = date.today().isoformat()
        if self.db:
            self.db.set_habit_log(habit_id, today_str, is_completed)
            self.load_habits()

    def load_habits(self) -> None:
        """Pobiera nawyki z bazy i odświeża interfejs użytkownika oraz wykres."""
        if not self.db:
            return

        # Czyszczenie dotychczasowych wierszy
        for child in self.scroll_habits.winfo_children():
            child.destroy()

        self.checkbox_vars.clear()
        self.current_habits = self.db.get_habits_summary()

        if not self.current_habits:
            empty_label = ctk.CTkLabel(
                self.scroll_habits,
                text="Brak nawyków. Wpisz nazwę u góry i kliknij 'Dodaj nawyk'.",
                font=ctk.CTkFont(size=14),
                text_color="gray60"
            )
            empty_label.pack(pady=40)
        else:
            for habit in self.current_habits:
                self._render_habit_row(habit)

        # Aktualizacja wykresu
        self._draw_chart()

    def _render_habit_row(self, habit: dict) -> None:
        """Tworzy wiersz z checkboxem ttk, passą oraz przyciskami edycji i usuwania."""
        row_card = ctk.CTkFrame(
            self.scroll_habits,
            fg_color="#2b2b2b",
            corner_radius=8,
            height=54
        )
        row_card.pack(fill="x", pady=4, padx=5)
        row_card.pack_propagate(False)

        # Zmienna dla ttk.Checkbutton z aktualnym statusem na dzisiaj
        var = tk.BooleanVar(value=habit["completed_today"])
        self.checkbox_vars[habit["id"]] = var

        # Checkbox z ttk.Checkbutton
        checkbutton = ttk.Checkbutton(
            row_card,
            text=f"  {habit['name']}",
            variable=var,
            style="Habit.TCheckbutton",
            command=lambda h_id=habit["id"], v=var: self.toggle_habit(h_id, v)
        )
        checkbutton.pack(side="left", padx=(15, 10), pady=10)

        # Przyciski akcji (prawa strona wiersza)
        delete_btn = ctk.CTkButton(
            row_card,
            text="Usuń",
            width=65,
            height=30,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#992d22",
            hover_color="#c0392b",
            command=lambda h_id=habit["id"], h_name=habit["name"]: self.confirm_delete_habit(h_id, h_name)
        )
        delete_btn.pack(side="right", padx=(6, 12), pady=10)

        edit_btn = ctk.CTkButton(
            row_card,
            text="Edytuj",
            width=65,
            height=30,
            font=ctk.CTkFont(size=12),
            fg_color="gray30",
            hover_color="gray40",
            command=lambda h_id=habit["id"], h_name=habit["name"]: self.open_edit_dialog(h_id, h_name)
        )
        edit_btn.pack(side="right", padx=4, pady=10)

        # Wskaźnik passy (streak)
        streak = habit["streak"]
        days_suffix = "dzień" if streak == 1 else "dni"
        badge_text = f"🔥 Passa: {streak} {days_suffix}" if streak > 0 else "Passa: 0 dni"
        badge_color = "#e67e22" if streak > 0 else "gray60"

        streak_badge = ctk.CTkLabel(
            row_card,
            text=badge_text,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=badge_color
        )
        streak_badge.pack(side="right", padx=15, pady=10)

    def open_edit_dialog(self, habit_id: int, current_name: str) -> None:
        """Otwiera okno dialogowe umożliwiające zmianę nazwy nawyku."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Edycja nawyku")
        dialog.geometry("420x200")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        # Wyśrodkowanie okna
        dialog.update_idletasks()
        parent = self.winfo_toplevel()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - 210
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 100
        dialog.geometry(f"+{max(0, x)}+{max(0, y)}")

        title_label = ctk.CTkLabel(
            dialog,
            text="Edytuj nazwę nawyku:",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        title_label.pack(pady=(20, 10), padx=25, anchor="w")

        entry = ctk.CTkEntry(dialog, height=38, font=ctk.CTkFont(size=13))
        entry.pack(fill="x", padx=25, pady=(0, 20))
        entry.insert(0, current_name)
        entry.focus()

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=25)

        def save_edit(event=None):
            new_name = entry.get().strip()
            if new_name and self.db:
                self.db.update_habit(habit_id, new_name)
                dialog.destroy()
                self.load_habits()

        entry.bind("<Return>", save_edit)

        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Anuluj",
            command=dialog.destroy,
            width=100,
            fg_color="gray40",
            hover_color="gray50"
        )
        cancel_btn.pack(side="left")

        save_btn = ctk.CTkButton(
            btn_frame,
            text="Zapisz",
            command=save_edit,
            width=100,
            fg_color="#1f538d",
            hover_color="#164273"
        )
        save_btn.pack(side="right")

    def confirm_delete_habit(self, habit_id: int, habit_name: str) -> None:
        """Wyświetla okno popup z prośbą o potwierdzenie usunięcia nawyku."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Potwierdzenie usunięcia")
        dialog.geometry("420x180")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        dialog.update_idletasks()
        parent = self.winfo_toplevel()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - 210
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 90
        dialog.geometry(f"+{max(0, x)}+{max(0, y)}")

        truncated_name = (habit_name[:40] + "...") if len(habit_name) > 40 else habit_name
        msg_label = ctk.CTkLabel(
            dialog,
            text=f"Czy na pewno chcesz usunąć nawyk:\n\"{truncated_name}\"?",
            font=ctk.CTkFont(size=14),
            wraplength=380,
            justify="center"
        )
        msg_label.pack(pady=(25, 20), padx=20)

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=30, pady=(0, 15))

        def on_confirm():
            dialog.destroy()
            if self.db:
                self.db.delete_habit(habit_id)
                self.load_habits()

        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Anuluj",
            command=dialog.destroy,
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

    def _draw_chart(self) -> None:
        """Rysuje poziomy wykres słupkowy passy nawyków na płótnie Canvas."""
        self.canvas.delete("all")

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        # Jeśli płótno nie zostało jeszcze zwymiarowane
        if width <= 50 or height <= 50:
            return

        if not self.current_habits:
            self.canvas.create_text(
                width // 2,
                height // 2,
                text="Brak nawyków do wyświetlenia na wykresie.",
                fill="gray60",
                font=("Segoe UI", 12)
            )
            return

        max_streak = max([h["streak"] for h in self.current_habits] + [1])
        # Zaokrąglenie osi X do czytelnych przedziałów (np. wielokrotność 5)
        axis_max = max(5, ((max_streak + 4) // 5) * 5)

        margin_left = 180
        margin_right = 80
        margin_top = 20
        margin_bottom = 35

        bar_area_width = width - margin_left - margin_right
        bar_area_height = height - margin_top - margin_bottom

        if bar_area_width <= 20 or bar_area_height <= 20:
            return

        # Rysowanie linii siatki i etykiet osi X
        tick_step = 1 if axis_max <= 5 else (2 if axis_max <= 10 else 5)
        for tick in range(0, axis_max + 1, tick_step):
            x = margin_left + (tick / axis_max) * bar_area_width
            # Pionowa linia siatki
            self.canvas.create_line(
                x, margin_top, x, height - margin_bottom,
                fill="#2e2e2e" if tick > 0 else "#4a4a4a",
                dash=(2, 4) if tick > 0 else ()
            )
            # Etykieta pod osią
            self.canvas.create_text(
                x,
                height - margin_bottom + 14,
                text=f"{tick}d",
                fill="gray60",
                font=("Segoe UI", 9)
            )

        # Oś bazowa (pozioma)
        self.canvas.create_line(
            margin_left, height - margin_bottom,
            width - margin_right, height - margin_bottom,
            fill="#4a4a4a"
        )

        n = len(self.current_habits)
        row_height = bar_area_height / n
        bar_height = min(22, max(12, row_height * 0.65))

        # Kolory słupków (odcienie pomarańczu/ognia dla passy)
        bar_colors = ["#e67e22", "#f39c12", "#d35400", "#e74c3c", "#3498db"]

        for idx, habit in enumerate(self.current_habits):
            y_center = margin_top + idx * row_height + row_height / 2
            streak = habit["streak"]

            # Nazwa nawyku (z lewej strony osi)
            name = habit["name"]
            if len(name) > 20:
                name = name[:18] + "..."

            self.canvas.create_text(
                margin_left - 12,
                y_center,
                text=name,
                fill="#ffffff",
                font=("Segoe UI", 10, "bold"),
                anchor="e"
            )

            # Rysowanie poziomego słupka
            bar_len = (streak / axis_max) * bar_area_width
            bar_color = bar_colors[idx % len(bar_colors)]

            if streak > 0:
                self.canvas.create_rectangle(
                    margin_left,
                    y_center - bar_height / 2,
                    margin_left + bar_len,
                    y_center + bar_height / 2,
                    fill=bar_color,
                    outline=""
                )
                # Wartość passy za słupkiem
                days_suffix = "d"
                self.canvas.create_text(
                    margin_left + bar_len + 8,
                    y_center,
                    text=f"{streak} {days_suffix}",
                    fill="#ffffff",
                    font=("Segoe UI", 10, "bold"),
                    anchor="w"
                )
            else:
                # Wskaźnik dla braku passy
                self.canvas.create_rectangle(
                    margin_left,
                    y_center - bar_height / 2,
                    margin_left + 3,
                    y_center + bar_height / 2,
                    fill="#444444",
                    outline=""
                )
                self.canvas.create_text(
                    margin_left + 8,
                    y_center,
                    text="0 d",
                    fill="gray60",
                    font=("Segoe UI", 9),
                    anchor="w"
                )
