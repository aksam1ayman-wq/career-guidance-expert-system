"""SQLite access layer. All SQL is parameterised; connections are always closed."""
import json
import os
import sqlite3
from contextlib import contextmanager

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


@contextmanager
def connect(path):
    """Context manager yielding a connection with foreign keys on; commits on success, rolls back on error."""
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_schema(conn):
    with open(SCHEMA_PATH, encoding="utf-8") as fh:
        conn.executescript(fh.read())


def seed_knowledge(conn):
    """Insert built-in careers and rules that are not stored yet (idempotent, never overwrites admin edits)."""
    from expert_system.knowledge_base import get_careers
    from expert_system.rules import get_rules
    for code, career in get_careers().items():
        conn.execute(
            "INSERT OR IGNORE INTO careers (career_code, title, description, category, profile_json) VALUES (?,?,?,?,?)",
            (code, career["name"], career["description"], career["category"], json.dumps(career)))
    for rule in get_rules():
        row = conn.execute("SELECT id FROM careers WHERE career_code = ?", (rule["career"],)).fetchone()
        if row:
            conn.execute(
                "INSERT OR IGNORE INTO rules (rule_id, career_id, conditions_json, explanation, weight, description, category) "
                "VALUES (?,?,?,?,?,?,?)",
                (rule["rule_id"], row["id"], json.dumps(rule["conditions"]), rule["explanation"], rule["weight"],
                 rule["description"], rule["category"]))


def ensure_database(path):
    """Create the schema and seed the knowledge base if needed."""
    with connect(path) as conn:
        init_schema(conn)
        seed_knowledge(conn)


# --------------------------------------------------------------------------- knowledge loading
def load_careers(conn):
    """Careers keyed by code, merging editable columns over the stored knowledge-base record."""
    careers = {}
    for row in conn.execute("SELECT * FROM careers ORDER BY id"):
        profile = json.loads(row["profile_json"])
        profile.update({"id": row["career_code"], "name": row["title"], "description": row["description"],
                        "category": row["category"], "db_id": row["id"]})
        careers[row["career_code"]] = profile
    return careers


def load_rules(conn):
    rules = []
    for row in conn.execute(
            "SELECT r.*, c.career_code FROM rules r JOIN careers c ON c.id = r.career_id ORDER BY r.id"):
        rules.append({"rule_id": row["rule_id"], "career": row["career_code"], "conditions": json.loads(row["conditions_json"]),
                      "explanation": row["explanation"], "weight": row["weight"], "description": row["description"],
                      "category": row["category"], "db_id": row["id"]})
    return rules


# --------------------------------------------------------------------------- assessments
def save_assessment(conn, profile, result):
    """Persist user, answers and top recommendations. Returns the assessment id."""
    age = profile.get("age")
    try:
        age = int(age) if age not in (None, "") else None
    except (TypeError, ValueError):
        age = None
    cur = conn.execute(
        "INSERT INTO users (full_name, age, education_level, university_major) VALUES (?,?,?,?)",
        (profile.get("full_name", "").strip(), age, profile.get("education_level"), profile.get("university_major", "").strip()))
    user_id = cur.lastrowid
    cur = conn.execute("INSERT INTO assessments (user_id, answers_json) VALUES (?,?)", (user_id, json.dumps(profile)))
    assessment_id = cur.lastrowid
    for item in result["top"]:
        db_id = item["career"].get("db_id")
        if db_id is None:
            continue
        conn.execute(
            "INSERT INTO recommendations (assessment_id, career_id, compatibility_score, explanation_json) VALUES (?,?,?,?)",
            (assessment_id, db_id, item["score"], json.dumps(item.get("explanation", {}))))
    return assessment_id


def get_assessment(conn, assessment_id):
    row = conn.execute(
        "SELECT a.id, a.answers_json, a.completed_at FROM assessments a WHERE a.id = ?", (assessment_id,)).fetchone()
    if not row:
        return None
    return {"id": row["id"], "profile": json.loads(row["answers_json"]), "completed_at": row["completed_at"]}


def recent_assessments(conn, limit=15):
    return conn.execute(
        "SELECT a.id, u.full_name, u.university_major, a.completed_at, "
        "(SELECT c.title FROM recommendations r JOIN careers c ON c.id = r.career_id WHERE r.assessment_id = a.id "
        " ORDER BY r.compatibility_score DESC LIMIT 1) AS top_career, "
        "(SELECT MAX(r.compatibility_score) FROM recommendations r WHERE r.assessment_id = a.id) AS top_score "
        "FROM assessments a JOIN users u ON u.id = a.user_id ORDER BY a.id DESC LIMIT ?", (limit,)).fetchall()


def count_rows(conn, table):
    if table not in ("users", "assessments", "careers", "rules", "recommendations"):
        raise ValueError("unknown table")
    return conn.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]


# --------------------------------------------------------------------------- admin edits
def add_career(conn, career):
    """Insert a new career. Returns its code."""
    row = conn.execute("SELECT COUNT(*) FROM careers").fetchone()[0]
    code = "C%d" % (row + 1)
    while conn.execute("SELECT 1 FROM careers WHERE career_code = ?", (code,)).fetchone():
        row += 1
        code = "C%d" % (row + 1)
    career["id"] = code
    conn.execute(
        "INSERT INTO careers (career_code, title, description, category, profile_json) VALUES (?,?,?,?,?)",
        (code, career["name"], career["description"], career["category"], json.dumps(career)))
    return code


def update_career(conn, code, name, description, category, extra=None):
    row = conn.execute("SELECT profile_json FROM careers WHERE career_code = ?", (code,)).fetchone()
    if not row:
        return False
    profile = json.loads(row["profile_json"])
    profile.update(extra or {})
    profile.update({"name": name, "description": description, "category": category})
    conn.execute("UPDATE careers SET title=?, description=?, category=?, profile_json=? WHERE career_code=?",
                 (name, description, category, json.dumps(profile), code))
    return True
