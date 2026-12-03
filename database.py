import sqlite3
from datetime import date, timedelta


class Database:
    """Klasa odpowiedzialna za zarządzanie bazą danych SQLite."""

    def __init__(self, db_name: str = "app_data.db"):
        self.db_name = db_name
        self.init_database()

    def get_connection(self) -> sqlite3.Connection:
        """Tworzy i zwraca nowe połączenie z bazą danych z włączoną obsługą kluczy obcych."""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_database(self) -> None:
        """Tworzy wymagane tabele w bazie danych."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Tabela zadań (zgodnie ze specyfikacją)
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Do zrobienia'
                );
                """
            )

            # Tabela nawyków (zgodnie ze specyfikacją)
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS habits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL
                );
                """
            )

            # Tabela historii/rejestru realizacji nawyków (np. codzienne odhaczanie)
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS habit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    habit_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Wykonane',
                    FOREIGN KEY (habit_id) REFERENCES habits (id) ON DELETE CASCADE,
                    UNIQUE(habit_id, date)
                );
                """
            )

            # Tabela łącząca zadania z nawykami (relacja wiele-do-wielu)
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS task_habit_link (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    habit_id INTEGER NOT NULL,
                    FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE,
                    FOREIGN KEY (habit_id) REFERENCES habits (id) ON DELETE CASCADE,
                    UNIQUE(task_id, habit_id)
                );
                """
            )

            conn.commit()

    def add_task(self, title: str, status: str = "Do zrobienia") -> int:
        """Dodaje nowe zadanie do bazy danych i zwraca jego ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO tasks (title, status) VALUES (?, ?);",
                (title.strip(), status)
            )
            conn.commit()
            return cursor.lastrowid

    def get_tasks(self, status: str | None = None) -> list[sqlite3.Row]:
        """Pobiera zadania z bazy danych. Jeśli podano status, filtruje po nim."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if status:
                cursor.execute(
                    "SELECT id, title, status FROM tasks WHERE status = ? ORDER BY id ASC;",
                    (status,)
                )
            else:
                cursor.execute(
                    "SELECT id, title, status FROM tasks ORDER BY id ASC;"
                )
            return cursor.fetchall()

    def update_task_status(self, task_id: int, new_status: str) -> None:
        """Aktualizuje status zadania w bazie danych."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE tasks SET status = ? WHERE id = ?;",
                (new_status, task_id)
            )
            conn.commit()

    def delete_task(self, task_id: int) -> None:
        """Usuwa zadanie z bazy danych."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM tasks WHERE id = ?;",
                (task_id,)
            )
            conn.commit()

    def add_habit(self, name: str) -> int:
        """Dodaje nowy nawyk do bazy danych i zwraca jego ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO habits (name) VALUES (?);",
                (name.strip(),)
            )
            conn.commit()
            return cursor.lastrowid

    def get_habits(self) -> list[sqlite3.Row]:
        """Pobiera listę wszystkich nawyków."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM habits ORDER BY id ASC;")
            return cursor.fetchall()

    def update_habit(self, habit_id: int, new_name: str) -> None:
        """Aktualizuje nazwę nawyku."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE habits SET name = ? WHERE id = ?;",
                (new_name.strip(), habit_id)
            )
            conn.commit()

    def delete_habit(self, habit_id: int) -> None:
        """Usuwa nawyk z bazy danych wraz z powiązanymi wpisami w habit_logs."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM habits WHERE id = ?;", (habit_id,))
            conn.commit()

    def set_habit_log(self, habit_id: int, log_date: str, is_completed: bool) -> None:
        """Zapisuje lub aktualizuje stan wykonania nawyku w wybranym dniu."""
        status = "Wykonane" if is_completed else "Niewykonane"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO habit_logs (habit_id, date, status)
                VALUES (?, ?, ?)
                ON CONFLICT(habit_id, date) DO UPDATE SET status = excluded.status;
                """,
                (habit_id, log_date, status)
            )
            conn.commit()

    def get_habit_completed_dates(self, habit_id: int) -> set[date]:
        """Zwraca zbiór dat, w których nawyk był oznaczony jako wykonany."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT date FROM habit_logs WHERE habit_id = ? AND status = 'Wykonane';",
                (habit_id,)
            )
            dates = set()
            for row in cursor.fetchall():
                try:
                    dates.add(date.fromisoformat(row["date"]))
                except ValueError:
                    pass
            return dates

    def get_habit_streak(self, habit_id: int) -> int:
        """Oblicza aktualną passę (liczbę dni z rzędu) dla danego nawyku."""
        completed_dates = self.get_habit_completed_dates(habit_id)
        if not completed_dates:
            return 0

        today = date.today()
        streak = 0

        if today in completed_dates:
            curr = today
        else:
            curr = today - timedelta(days=1)
            if curr not in completed_dates:
                return 0

        while curr in completed_dates:
            streak += 1
            curr -= timedelta(days=1)

        return streak

    def get_habits_summary(self) -> list[dict]:
        """Pobiera nawyki wraz ze statusem na dziś oraz liczbą dni passy."""
        habits = self.get_habits()
        today_str = date.today().isoformat()
        result = []

        with self.get_connection() as conn:
            cursor = conn.cursor()
            for habit in habits:
                habit_id = habit["id"]
                cursor.execute(
                    "SELECT status FROM habit_logs WHERE habit_id = ? AND date = ?;",
                    (habit_id, today_str)
                )
                row = cursor.fetchone()
                completed_today = (row is not None and row["status"] == "Wykonane")
                streak = self.get_habit_streak(habit_id)

                result.append({
                    "id": habit_id,
                    "name": habit["name"],
                    "completed_today": completed_today,
                    "streak": streak
                })
        return result



