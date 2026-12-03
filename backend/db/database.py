import sqlite3, json
from contextlib import contextmanager
from backend.config import DATABASE_PATH

def connect():
    conn = sqlite3.connect(DATABASE_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS students(
          id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL,
          email TEXT UNIQUE, college TEXT, branch TEXT, cgpa REAL DEFAULT 0,
          graduation_year INTEGER, career_goal TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS profiles(
          student_id INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
          skills TEXT DEFAULT '[]', programming_level TEXT DEFAULT 'Beginner',
          projects TEXT DEFAULT '[]', certifications TEXT DEFAULT '[]',
          interests TEXT DEFAULT '[]', soft_skills TEXT DEFAULT '[]',
          updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS assessments(
          id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER REFERENCES students(id),
          total_questions INTEGER, duration_minutes INTEGER, started_at TEXT DEFAULT CURRENT_TIMESTAMP,
          finished_at TEXT, score REAL DEFAULT 0, max_score REAL DEFAULT 0, status TEXT DEFAULT 'in_progress',
          breakdown TEXT DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS assessment_answers(
          id INTEGER PRIMARY KEY AUTOINCREMENT, attempt_id INTEGER REFERENCES assessments(id) ON DELETE CASCADE,
          question_id TEXT, category TEXT, qtype TEXT, answer TEXT, awarded REAL, max_marks REAL,
          feedback TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS project_reviews(
          id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER REFERENCES students(id),
          repo_url TEXT, project_name TEXT, score REAL, report TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS interviews(
          id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER REFERENCES students(id),
          interview_type TEXT, started_at TEXT DEFAULT CURRENT_TIMESTAMP,
          finished_at TEXT, score REAL DEFAULT 0, status TEXT DEFAULT 'in_progress'
        );
        CREATE TABLE IF NOT EXISTS interview_answers(
          id INTEGER PRIMARY KEY AUTOINCREMENT, interview_id INTEGER REFERENCES interviews(id) ON DELETE CASCADE,
          question_id TEXT, category TEXT, question TEXT, answer TEXT, score REAL, feedback TEXT
        );
        CREATE TABLE IF NOT EXISTS predictions(
          id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER REFERENCES students(id),
          readiness REAL, report TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS roadmaps(
          id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER REFERENCES students(id),
          report TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)

@contextmanager
def db():
    c = connect()
    try:
        yield c
        c.commit()
    finally:
        c.close()

def rowdict(row):
    return dict(row) if row else None

def loads(value):
    try: return json.loads(value or "[]")
    except Exception: return []
