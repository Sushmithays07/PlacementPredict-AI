from backend.db.database import db, loads
import json

def create_student(data):
    with db() as c:
        cur = c.execute("""INSERT INTO students(full_name,email,college,branch,cgpa,graduation_year,career_goal)
          VALUES(?,?,?,?,?,?,?)""",(data.full_name,data.email,data.college,data.branch,data.cgpa,data.graduation_year,data.career_goal))
        sid = cur.lastrowid
        c.execute("INSERT INTO profiles(student_id) VALUES(?)",(sid,))
    return get_student(sid)

def update_profile(student_id, data):
    with db() as c:
        if not c.execute("SELECT id FROM students WHERE id=?",(student_id,)).fetchone():
            return None
        c.execute("""UPDATE students SET full_name=?,email=?,college=?,branch=?,cgpa=?,graduation_year=?,career_goal=? WHERE id=?""",
          (data.full_name,data.email,data.college,data.branch,data.cgpa,data.graduation_year,data.career_goal,student_id))
        c.execute("""INSERT INTO profiles(student_id,skills,programming_level,projects,certifications,interests,soft_skills,updated_at)
          VALUES(?,?,?,?,?,?,?,CURRENT_TIMESTAMP)
          ON CONFLICT(student_id) DO UPDATE SET skills=excluded.skills,programming_level=excluded.programming_level,
          projects=excluded.projects,certifications=excluded.certifications,interests=excluded.interests,
          soft_skills=excluded.soft_skills,updated_at=CURRENT_TIMESTAMP""",
          (student_id,json.dumps(data.skills),data.programming_level,json.dumps(data.projects),json.dumps(data.certifications),json.dumps(data.interests),json.dumps(data.soft_skills)))
    return get_student(student_id)

def get_student(student_id):
    with db() as c:
        s=c.execute("SELECT * FROM students WHERE id=?",(student_id,)).fetchone()
        p=c.execute("SELECT * FROM profiles WHERE student_id=?",(student_id,)).fetchone()
        if not s: return None
        result=dict(s)
        result["profile"] = dict(p) if p else {}
        for k in ["skills","projects","certifications","interests","soft_skills"]:
            result["profile"][k]=loads(result["profile"].get(k))
        return result
