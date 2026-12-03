from backend.db.database import db, loads
import json

def predict(student_id):
    with db() as c:
        s=c.execute("SELECT * FROM students WHERE id=?",(student_id,)).fetchone()
        p=c.execute("SELECT * FROM profiles WHERE student_id=?",(student_id,)).fetchone()
        if not s: return None
        assessments=c.execute("SELECT score,max_score FROM assessments WHERE student_id=? AND status='completed' ORDER BY id DESC LIMIT 3",(student_id,)).fetchall()
        projects=c.execute("SELECT score FROM project_reviews WHERE student_id=? ORDER BY id DESC LIMIT 3",(student_id,)).fetchall()
        interviews=c.execute("SELECT score FROM interviews WHERE student_id=? AND status='completed' ORDER BY id DESC LIMIT 3",(student_id,)).fetchall()
    profile=dict(p) if p else {}
    skills=loads(profile.get("skills"))
    cgpa=float(s["cgpa"] or 0)
    academics=min(100,cgpa/10*100)
    skill_score=sum((r["score"]/r["max_score"]*100) for r in assessments if r["max_score"]) / max(1,len(assessments)) if assessments else 0
    project_score=sum(r["score"] for r in projects)/len(projects) if projects else 0
    interview_score=sum(r["score"] for r in interviews)/len(interviews) if interviews else 0
    profile_score=min(100, len(skills)*8 + (10 if profile.get("projects") and profile["projects"]!="[]" else 0) + (10 if profile.get("certifications") and profile["certifications"]!="[]" else 0))
    components={"Academics":round(academics,1),"Skill assessment":round(skill_score,1),
      "Project evidence":round(project_score,1),"Interview performance":round(interview_score,1),"Profile completeness":round(profile_score,1)}
    weights={"Academics":.15,"Skill assessment":.35,"Project evidence":.20,"Interview performance":.20,"Profile completeness":.10}
    # Missing evidence is not treated as a zero: reweight only available signals.
    available={k:v for k,v in components.items() if not (k in ["Skill assessment","Project evidence","Interview performance"] and v==0)}
    readiness=round(sum(components[k]*weights[k] for k in available)/sum(weights[k] for k in available),1) if available else 0
    gaps=[k for k,v in components.items() if v<65]
    report={"readiness_score":readiness,"label":"Strong readiness" if readiness>=80 else "Developing readiness" if readiness>=60 else "Needs focused preparation",
      "components":components,"weights":weights,"evidence_available":list(available),
      "priority_areas":gaps or ["Maintain consistent practice"],
      "interpretation":"This is an explainable readiness index, not a guaranteed placement probability. Its reliability improves as verified assessment, project and interview evidence is added."}
    with db() as c:
        c.execute("INSERT INTO predictions(student_id,readiness,report) VALUES(?,?,?)",(student_id,readiness,json.dumps(report)))
    return report
