import json, random, time
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from backend.db.database import db
from backend.schemas import StudentIn, ProfileIn, AssessmentStart, AnswerIn, InterviewStart, InterviewAnswer
from agents.student_profiling.agent import create_student, update_profile, get_student
from agents.skill_assessment.agent import QUESTIONS, public_question, evaluate
from agents.github_intelligence.agent import inspect_repo
from agents.placement_prediction.agent import predict
from agents.interview_mate.agent import QUESTIONS as INTERVIEW_QS, evaluate_answer
from agents.career_roadmap.agent import build_roadmap
from ai.ollama_client import ollama_status
import zipfile, io

router=APIRouter()
@router.get("/health")
def health(): return {"status":"ok","ollama":ollama_status()}

@router.post("/students")
def add_student(data:StudentIn):
    try: return create_student(data)
    except Exception as e: raise HTTPException(400,str(e))

@router.get("/students/{sid}")
def student(sid:int):
    r=get_student(sid)
    if not r: raise HTTPException(404,"Student not found")
    return r

@router.put("/students/{sid}/profile")
def profile(sid:int,data:ProfileIn):
    r=update_profile(sid,data)
    if not r: raise HTTPException(404,"Student not found")
    return r

@router.get("/students")
def students():
    with db() as c: return [dict(x) for x in c.execute("SELECT id,full_name,email,cgpa,career_goal FROM students ORDER BY id DESC")]

@router.post("/assessment/start")
def assessment_start(data:AssessmentStart):
    if not get_student(data.student_id): raise HTTPException(404,"Create the student profile first.")
    if data.total_questions!=30: raise HTTPException(400,"This build is configured for 30 questions.")
    selected=[q for q in QUESTIONS if q[1] in data.categories]
    if len(selected)<30: # 30-question session samples from full bank with balanced coverage
        selected=QUESTIONS[:]
    random.shuffle(selected)
    selected=selected[:30]
    with db() as c:
        cur=c.execute("INSERT INTO assessments(student_id,total_questions,duration_minutes,max_score) VALUES(?,?,?,?)",
          (data.student_id,30,data.duration_minutes,sum(float(q[6]) for q in selected)))
        aid=cur.lastrowid
    return {"attempt_id":aid,"total_questions":30,"duration_minutes":data.duration_minutes,"first_question":public_question(selected[0]),
            "question_order":[q[0] for q in selected]}

@router.get("/assessment/{aid}/question/{number}")
def assessment_question(aid:int,number:int):
    with db() as c:
        a=c.execute("SELECT * FROM assessments WHERE id=?",(aid,)).fetchone()
    if not a: raise HTTPException(404,"Assessment not found")
    # Store deterministic shuffled order in memory-free JSON in breakdown until completion.
    order=json.loads(a["breakdown"]) if a["breakdown"] and a["breakdown"]!="{}" else None
    if order is None:
        order=[q[0] for q in QUESTIONS]; random.Random(aid).shuffle(order)
        with db() as c: c.execute("UPDATE assessments SET breakdown=? WHERE id=?",(json.dumps(order),aid))
    if number<1 or number>30: raise HTTPException(404,"Question number out of range")
    q=next(x for x in QUESTIONS if x[0]==order[number-1])
    return public_question(q)

@router.post("/assessment/{aid}/answer")
def assessment_answer(aid:int,data:AnswerIn):
    q=next((x for x in QUESTIONS if x[0]==data.question_id),None)
    if not q: raise HTTPException(404,"Question not found")
    with db() as c:
        a=c.execute("SELECT * FROM assessments WHERE id=?",(aid,)).fetchone()
        if not a or a["status"]!="in_progress": raise HTTPException(400,"Assessment is not active.")
        exists=c.execute("SELECT id FROM assessment_answers WHERE attempt_id=? AND question_id=?",(aid,data.question_id)).fetchone()
        if exists: raise HTTPException(409,"This question has already been answered.")
    result=evaluate(data.question_id,data.answer)
    with db() as c:
        c.execute("""INSERT INTO assessment_answers(attempt_id,question_id,category,qtype,answer,awarded,max_marks,feedback)
          VALUES(?,?,?,?,?,?,?,?)""",(aid,data.question_id,q[1],q[2],data.answer,result["score"],result["max_score"],result["feedback"]))
    return result

@router.post("/assessment/{aid}/finish")
def assessment_finish(aid:int):
    with db() as c:
        a=c.execute("SELECT * FROM assessments WHERE id=?",(aid,)).fetchone()
        if not a: raise HTTPException(404,"Assessment not found")
        rows=c.execute("SELECT * FROM assessment_answers WHERE attempt_id=?",(aid,)).fetchall()
        score=sum(r["awarded"] or 0 for r in rows); max_score=a["max_score"] or 0
        pct=round(score/max_score*100,1) if max_score else 0
        breakdown={}
        for r in rows:
            b=breakdown.setdefault(r["category"],{"score":0,"max_score":0,"answered":0})
            b["score"]+=r["awarded"] or 0; b["max_score"]+=r["max_marks"] or 0; b["answered"]+=1
        for b in breakdown.values(): b["percentage"]=round(b["score"]/b["max_score"]*100,1) if b["max_score"] else 0
        c.execute("UPDATE assessments SET status='completed',finished_at=CURRENT_TIMESTAMP,score=?,breakdown=? WHERE id=?",
          (score,json.dumps(breakdown),aid))
    return {"attempt_id":aid,"score":score,"max_score":max_score,"percentage":pct,"answered":len(rows),"total_questions":a["total_questions"],"breakdown":breakdown}

@router.get("/assessment/{aid}/result")
def assessment_result(aid:int):
    with db() as c:
        a=c.execute("SELECT * FROM assessments WHERE id=?",(aid,)).fetchone()
        if not a: raise HTTPException(404,"Assessment not found")
        answers=[dict(r) for r in c.execute("SELECT question_id,category,qtype,answer,awarded,max_marks,feedback FROM assessment_answers WHERE attempt_id=?",(aid,))]
    return {"assessment":dict(a),"answers":answers}

@router.get("/students/{sid}/projects")
def student_projects(sid:int):
    """Return every saved project review for one student, newest first."""
    if not get_student(sid): raise HTTPException(404,"Student not found")
    with db() as c:
        rows=c.execute("""SELECT id,student_id,repo_url,project_name,score,report,created_at
          FROM project_reviews WHERE student_id=? ORDER BY id DESC""",(sid,)).fetchall()
    items=[]
    for row in rows:
        item=dict(row)
        try: item["report"]=json.loads(item.get("report") or "{}")
        except (TypeError,ValueError): item["report"]={}
        items.append(item)
    return {"student_id":sid,"count":len(items),"projects":items}

@router.post("/projects/analyze")
def analyze_project(student_id:int,repo_url:str,project_name:str=""):
    if not get_student(student_id): raise HTTPException(404,"Student not found")
    try: report=inspect_repo(repo_url)
    except Exception as e: raise HTTPException(400,f"Repository analysis failed: {e}")
    report["project_name"]=project_name or report.get("repository")
    with db() as c:
        cur=c.execute("INSERT INTO project_reviews(student_id,repo_url,project_name,score,report) VALUES(?,?,?,?,?)",
          (student_id,repo_url,report["project_name"],report["score"],json.dumps(report)))
        report["review_id"]=cur.lastrowid
    return report

@router.post("/projects/upload-zip")
async def upload_project(student_id:int=Form(...),project_name:str=Form(...),file:UploadFile=File(...)):
    if not get_student(student_id): raise HTTPException(404,"Student not found")
    if not file.filename.lower().endswith(".zip"): raise HTTPException(400,"Upload a ZIP file.")
    raw=await file.read()
    if len(raw)>15*1024*1024: raise HTTPException(413,"ZIP must be smaller than 15 MB.")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names=[n for n in z.namelist() if not n.endswith("/") and not any(x in n.split("/") for x in ["node_modules",".git","venv","__pycache__"])]
        exts={}
        for n in names:
            ext=n.rsplit(".",1)[-1].lower() if "." in n else ""
            exts[ext]=exts.get(ext,0)+1
        score=min(95,round(20+min(len(names),35)+ (12 if any("readme" in n.lower() for n in names) else 0)+(8 if any("test" in n.lower() for n in names) else 0),1))
        report={"project_name":project_name,"file_count":len(names),"extensions":exts,"score":score,
          "strengths":["Project archive was read successfully."],"improvement_plan":["Add a clear README and setup instructions.","Include tests for key features.","Separate UI, business logic and data access into maintainable modules."],
          "limitations":["ZIP inspection is static; source code is not executed."]}
    except zipfile.BadZipFile: raise HTTPException(400,"The uploaded file is not a valid ZIP archive.")
    with db() as c:
        cur=c.execute("INSERT INTO project_reviews(student_id,project_name,score,report) VALUES(?,?,?,?)",(student_id,project_name,score,json.dumps(report)))
        report["review_id"]=cur.lastrowid
    return report

@router.post("/prediction/{sid}")
def prediction(sid:int):
    r=predict(sid)
    if not r: raise HTTPException(404,"Student not found")
    return r

@router.post("/interview/start")
def interview_start(data:InterviewStart):
    if not get_student(data.student_id): raise HTTPException(404,"Student not found")
    with db() as c:
        cur=c.execute("INSERT INTO interviews(student_id,interview_type) VALUES(?,?)",(data.student_id,data.interview_type))
        iid=cur.lastrowid
    return {"interview_id":iid,"total_questions":len(INTERVIEW_QS),"duration_minutes":18,"question":INTERVIEW_QS[0]}

@router.post("/interview/{iid}/answer")
def interview_answer(iid:int,data:InterviewAnswer):
    q=next((x for x in INTERVIEW_QS if x["id"]==data.question_id),None)
    if not q: raise HTTPException(404,"Question not found")
    result=evaluate_answer(q,data.answer)
    with db() as c:
        c.execute("INSERT INTO interview_answers(interview_id,question_id,category,question,answer,score,feedback) VALUES(?,?,?,?,?,?,?)",
          (iid,q["id"],q["category"],q["question"],data.answer,result["score"],json.dumps(result)))
        done=c.execute("SELECT COUNT(*) n FROM interview_answers WHERE interview_id=?",(iid,)).fetchone()["n"]
        if done>=len(INTERVIEW_QS):
            avg=c.execute("SELECT AVG(score) v FROM interview_answers WHERE interview_id=?",(iid,)).fetchone()["v"] or 0
            c.execute("UPDATE interviews SET status='completed',finished_at=CURRENT_TIMESTAMP,score=? WHERE id=?",(avg*10,iid))
    return {"evaluation":result,"answered":done,"total":len(INTERVIEW_QS),"next_question":INTERVIEW_QS[done] if done<len(INTERVIEW_QS) else None}

@router.post("/interview/{iid}/finish")
def interview_finish(iid:int):
    with db() as c:
        interview=c.execute("SELECT * FROM interviews WHERE id=?",(iid,)).fetchone()
        if not interview: raise HTTPException(404,"Interview not found")
        if interview["status"]=="in_progress":
            avg=c.execute("SELECT AVG(score) v FROM interview_answers WHERE interview_id=?",(iid,)).fetchone()["v"] or 0
            c.execute("UPDATE interviews SET status='completed',finished_at=CURRENT_TIMESTAMP,score=? WHERE id=?",(avg*10,iid))
    return {"status":"completed","interview_id":iid}

@router.get("/interview/{iid}/result")
def interview_result(iid:int):
    with db() as c:
        i=c.execute("SELECT * FROM interviews WHERE id=?",(iid,)).fetchone()
        if not i: raise HTTPException(404,"Interview not found")
        ans=[dict(x) for x in c.execute("SELECT * FROM interview_answers WHERE interview_id=?",(iid,))]
    return {"interview":dict(i),"answers":ans}

@router.post("/roadmap/{sid}")
def roadmap(sid:int):
    r=build_roadmap(sid)
    if not r: raise HTTPException(404,"Student not found")
    return r
