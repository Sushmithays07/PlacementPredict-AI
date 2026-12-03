from backend.db.database import db
import json

def build_roadmap(student_id):
    with db() as c:
        s=c.execute("SELECT * FROM students WHERE id=?",(student_id,)).fetchone()
        if not s: return None
        pred=c.execute("SELECT report FROM predictions WHERE student_id=? ORDER BY id DESC LIMIT 1",(student_id,)).fetchone()
        proj=c.execute("SELECT report FROM project_reviews WHERE student_id=? ORDER BY id DESC LIMIT 1",(student_id,)).fetchone()
        ans=c.execute("SELECT category, AVG(awarded*1.0/NULLIF(max_marks,0))*100 AS pct FROM assessment_answers a JOIN assessments t ON a.attempt_id=t.id WHERE t.student_id=? GROUP BY category",(student_id,)).fetchall()
    priorities=[]
    if ans:
        priorities += [f"Revise {r['category']} fundamentals and solve targeted practice questions." for r in sorted(ans,key=lambda x:(x["pct"] or 0)) if (r["pct"] or 0)<70]
    if proj:
        try: priorities += json.loads(proj["report"]).get("improvement_plan",[])
        except: pass
    if not priorities: priorities=["Complete a timed skill assessment to establish a baseline.","Build and document one end-to-end project.","Practise explaining technical decisions aloud."]
    plan={"student_id":student_id,"weeks":[
      {"week":1,"focus":"Close foundational skill gaps","tasks":priorities[:3]},
      {"week":2,"focus":"Strengthen project evidence","tasks":["Improve project structure and error handling.","Add tests, a clear README and screenshots.","Prepare a concise explanation of your contribution."]},
      {"week":3,"focus":"Interview practice","tasks":["Practise technical problem explanations.","Prepare STAR-format behavioural examples.","Record and review a two-minute self-introduction."]},
      {"week":4,"focus":"Measure progress","tasks":["Retake a timed assessment.","Complete a mock interview.","Review readiness changes and set the next goals."]}
    ],"note":"This plan is a starting point. Complete more activities to make recommendations more specific."}
    with db() as c: c.execute("INSERT INTO roadmaps(student_id,report) VALUES(?,?)",(student_id,json.dumps(plan)))
    return plan
