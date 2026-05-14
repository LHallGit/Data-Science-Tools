import sqlite3
import json
from pathlib import Path
from datetime import datetime

DB_PATH = Path.home() / ".hiit_app" / "workout.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS user_profile (
                id INTEGER PRIMARY KEY DEFAULT 1,
                name TEXT DEFAULT 'User',
                weight_kg REAL DEFAULT 75.0,
                age INTEGER DEFAULT 30,
                sex TEXT DEFAULT 'male',
                fitness_level TEXT DEFAULT 'intermediate',
                primary_goal TEXT DEFAULT 'fat_burning',
                preferred_duration INTEGER DEFAULT 20,
                api_key TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            INSERT OR IGNORE INTO user_profile (id) VALUES (1);

            CREATE TABLE IF NOT EXISTS exercises (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                muscles_primary TEXT NOT NULL DEFAULT '[]',
                muscles_secondary TEXT NOT NULL DEFAULT '[]',
                equipment TEXT NOT NULL DEFAULT 'bodyweight',
                difficulty TEXT NOT NULL DEFAULT 'intermediate',
                met_value REAL NOT NULL DEFAULT 5.0,
                description TEXT DEFAULT '',
                is_custom INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS workout_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                work_time INTEGER DEFAULT 20,
                rest_time INTEGER DEFAULT 10,
                rounds INTEGER DEFAULT 8,
                rest_between_rounds INTEGER DEFAULT 60,
                equipment_type TEXT DEFAULT 'bodyweight',
                exercises TEXT NOT NULL DEFAULT '[]',
                workout_type TEXT DEFAULT 'custom',
                is_ai_generated INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS workout_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_id INTEGER,
                workout_name TEXT NOT NULL,
                started_at TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                duration_seconds INTEGER NOT NULL,
                exercises_completed TEXT NOT NULL DEFAULT '[]',
                rounds_completed INTEGER DEFAULT 0,
                calories_burned REAL DEFAULT 0,
                notes TEXT DEFAULT '',
                FOREIGN KEY (template_id) REFERENCES workout_templates(id)
            );

            CREATE TABLE IF NOT EXISTS ai_suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_text TEXT NOT NULL,
                suggestion_json TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                template_id INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (template_id) REFERENCES workout_templates(id)
            );

            CREATE TABLE IF NOT EXISTS equipment_inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                equipment_name TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                is_owned INTEGER DEFAULT 0
            );
        """)


# ── Profile ──────────────────────────────────────────────────────────────────

def get_profile():
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM user_profile WHERE id=1").fetchone()
        return dict(row) if row else {}


def save_profile(data: dict):
    data["updated_at"] = datetime.now().isoformat()
    cols = ", ".join(f"{k}=?" for k in data)
    with get_connection() as conn:
        conn.execute(f"UPDATE user_profile SET {cols} WHERE id=1", list(data.values()))


# ── Exercises ─────────────────────────────────────────────────────────────────

def get_all_exercises():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM exercises ORDER BY name").fetchall()
        return [dict(r) for r in rows]


def get_exercises_by_equipment(equipment_types: list):
    placeholders = ",".join("?" * len(equipment_types))
    with get_connection() as conn:
        rows = conn.execute(
            f"SELECT * FROM exercises WHERE equipment IN ({placeholders}) ORDER BY name",
            equipment_types,
        ).fetchall()
        return [dict(r) for r in rows]


def get_exercise_by_id(exercise_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM exercises WHERE id=?", (exercise_id,)).fetchone()
        return dict(row) if row else None


def insert_exercise(data: dict):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO exercises (name, muscles_primary, muscles_secondary,
               equipment, difficulty, met_value, description, is_custom)
               VALUES (?,?,?,?,?,?,?,?)""",
            (
                data["name"],
                json.dumps(data.get("muscles_primary", [])),
                json.dumps(data.get("muscles_secondary", [])),
                data.get("equipment", "bodyweight"),
                data.get("difficulty", "intermediate"),
                data.get("met_value", 5.0),
                data.get("description", ""),
                data.get("is_custom", 0),
            ),
        )


def update_exercise(exercise_id: int, data: dict):
    with get_connection() as conn:
        conn.execute(
            """UPDATE exercises SET name=?, muscles_primary=?, muscles_secondary=?,
               equipment=?, difficulty=?, met_value=?, description=?
               WHERE id=?""",
            (
                data["name"],
                json.dumps(data.get("muscles_primary", [])),
                json.dumps(data.get("muscles_secondary", [])),
                data.get("equipment", "bodyweight"),
                data.get("difficulty", "intermediate"),
                data.get("met_value", 5.0),
                data.get("description", ""),
                exercise_id,
            ),
        )


def delete_exercise(exercise_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM exercises WHERE id=?", (exercise_id,))


def exercises_seeded():
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM exercises").fetchone()[0]
        return count > 0


# ── Workout Templates ─────────────────────────────────────────────────────────

def get_all_templates():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM workout_templates ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_template(template_id: int):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM workout_templates WHERE id=?", (template_id,)
        ).fetchone()
        return dict(row) if row else None


def insert_template(data: dict) -> int:
    now = datetime.now().isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO workout_templates
               (name, description, work_time, rest_time, rounds,
                rest_between_rounds, equipment_type, exercises,
                workout_type, is_ai_generated, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                data["name"],
                data.get("description", ""),
                data.get("work_time", 20),
                data.get("rest_time", 10),
                data.get("rounds", 8),
                data.get("rest_between_rounds", 60),
                data.get("equipment_type", "bodyweight"),
                json.dumps(data.get("exercises", [])),
                data.get("workout_type", "custom"),
                data.get("is_ai_generated", 0),
                now,
                now,
            ),
        )
        return cur.lastrowid


def update_template(template_id: int, data: dict):
    data["updated_at"] = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """UPDATE workout_templates SET name=?, description=?, work_time=?,
               rest_time=?, rounds=?, rest_between_rounds=?, equipment_type=?,
               exercises=?, workout_type=?, updated_at=?
               WHERE id=?""",
            (
                data["name"],
                data.get("description", ""),
                data.get("work_time", 20),
                data.get("rest_time", 10),
                data.get("rounds", 8),
                data.get("rest_between_rounds", 60),
                data.get("equipment_type", "bodyweight"),
                json.dumps(data.get("exercises", [])),
                data.get("workout_type", "custom"),
                data["updated_at"],
                template_id,
            ),
        )


def delete_template(template_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM workout_templates WHERE id=?", (template_id,))


# ── Workout History ───────────────────────────────────────────────────────────

def insert_history(data: dict) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO workout_history
               (template_id, workout_name, started_at, completed_at,
                duration_seconds, exercises_completed, rounds_completed,
                calories_burned, notes)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                data.get("template_id"),
                data["workout_name"],
                data["started_at"],
                data["completed_at"],
                data["duration_seconds"],
                json.dumps(data.get("exercises_completed", [])),
                data.get("rounds_completed", 0),
                data.get("calories_burned", 0),
                data.get("notes", ""),
            ),
        )
        return cur.lastrowid


def get_history(limit: int = 100):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM workout_history ORDER BY completed_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_recent_history(days: int = 14):
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT * FROM workout_history
               WHERE completed_at >= datetime('now', ?)
               ORDER BY completed_at DESC""",
            (f"-{days} days",),
        ).fetchall()
        return [dict(r) for r in rows]


# ── AI Suggestions ────────────────────────────────────────────────────────────

def insert_ai_suggestion(request_text: str, suggestion_json: dict) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO ai_suggestions (request_text, suggestion_json) VALUES (?,?)",
            (request_text, json.dumps(suggestion_json)),
        )
        return cur.lastrowid


def update_ai_suggestion_status(suggestion_id: int, status: str, template_id: int = None):
    with get_connection() as conn:
        conn.execute(
            "UPDATE ai_suggestions SET status=?, template_id=? WHERE id=?",
            (status, template_id, suggestion_id),
        )


def get_last_ai_suggestion():
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM ai_suggestions ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None


# ── Equipment Inventory ───────────────────────────────────────────────────────

def get_inventory() -> list:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM equipment_inventory ORDER BY id"
        ).fetchall()
        return [dict(r) for r in rows]


def get_owned_equipment() -> list:
    """Return list of equipment_name strings the user has marked as owned."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT equipment_name FROM equipment_inventory WHERE is_owned=1"
        ).fetchall()
        return [r["equipment_name"] for r in rows]


def set_equipment_owned(equipment_name: str, is_owned: bool):
    with get_connection() as conn:
        conn.execute(
            "UPDATE equipment_inventory SET is_owned=? WHERE equipment_name=?",
            (1 if is_owned else 0, equipment_name),
        )


def inventory_seeded() -> bool:
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM equipment_inventory").fetchone()[0]
        return count > 0


def seed_inventory(items: list):
    """Insert inventory items; items is list of (equipment_name, display_name, is_owned)."""
    with get_connection() as conn:
        conn.executemany(
            "INSERT OR IGNORE INTO equipment_inventory (equipment_name, display_name, is_owned) VALUES (?,?,?)",
            items,
        )
