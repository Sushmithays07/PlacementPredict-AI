import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from backend.config import DATABASE_PATH
from backend.db.database import init_db
from backend.main import app

def setup_module():
    init_db()

def test_health():
    with TestClient(app) as client:
        assert client.get("/api/health").status_code==200

def test_student_and_assessment_flow():
    with TestClient(app) as client:
        s=client.post("/api/students",json={"full_name":"Demo Student","email":None,"cgpa":8.2,"career_goal":"Software Engineer"})
        assert s.status_code==200, s.text
        sid=s.json()["id"]
        start=client.post("/api/assessment/start",json={"student_id":sid,"total_questions":30,"duration_minutes":25})
        assert start.status_code==200, start.text
        aid=start.json()["attempt_id"]
        q=start.json()["first_question"]
        answer="Set" if q["type"]=="MCQ" else "A clear example answer that explains the core concept and gives relevant details."
        r=client.post(f"/api/assessment/{aid}/answer",json={"question_id":q["question_id"],"answer":answer})
        assert r.status_code==200, r.text
        finish=client.post(f"/api/assessment/{aid}/finish")
        assert finish.status_code==200, finish.text
