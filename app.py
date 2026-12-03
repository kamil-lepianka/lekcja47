import tkinter as tk
from tkinter import ttk
import customtkinter as ctk

from database import Database
from views import TasksView, HabitsView


class App(ctk.CTk):
    """Główne okno aplikacji."""

    def __init__(self):
        super().__init__()

        # Podstawowa konfiguracja okna
        self.title("Aplikacja do zarzadzania zadaniami")
        self.geometry("1200x800")
        self.minsize(900, 600)

        # Inicjalizacja bazy danych
        self.db = Database()

        # Konfiguracja stylu ttk dla spójności z CustomTkinter
        self._setup_ttk_style()

        # Tworzenie widoku głównego z ttk.Notebook
        self._create_widgets()

    def _setup_ttk_style(self) -> None:
        """Dostosowuje wygląd ttk.Notebook do stylu CustomTkinter."""
        style = ttk.Style()
        style.theme_use("default")

        # Kolorystyka dopasowana do ciemnego motywu
        bg_color = "#242424"
        tab_bg = "#2b2b2b"
        tab_active_bg = "#1f538d"
        fg_color = "#ffffff"

        style.configure(
            "TNotebook",
            background=bg_color,
            borderwidth=0,
            tabmargins=[10, 10, 10, 0]
        )
        style.configure(
            "TNotebook.Tab",
            background=tab_bg,
            foreground=fg_color,
            padding=[25, 10],
            font=("Segoe UI", 11, "bold"),
            borderwidth=0
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", tab_active_bg), ("active", "#3a3a3a")],
            foreground=[("selected", fg_color), ("active", fg_color)]
        )

    def _create_widgets(self) -> None:
        """Tworzy komponenty interfejsu użytkownika."""
        # Główny kontener Notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=20)

        # Inicjalizacja widoków zakładek
        self.tasks_view = TasksView(self.notebook, db=self.db)
        self.habits_view = HabitsView(self.notebook, db=self.db)

        # Dodanie zakładek do Notebooka
        self.notebook.add(self.tasks_view, text="Zadania")
        self.notebook.add(self.habits_view, text="Nawyki")
