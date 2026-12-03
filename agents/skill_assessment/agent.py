import json, re
from ai.ollama_client import generate

QUESTIONS = [
("PY01","Python","MCQ","Which collection stores unique values?","Set","List|Tuple|Set|Dictionary","1"),
("PY02","Python","MCQ","What does len([2,4,6]) return?","3","2|3|6|Error","1"),
("PY03","Python","SHORT","Explain the difference between a list and a tuple.","A list is mutable; a tuple is immutable. Both are ordered collections.","","3"),
("PY04","Python","CODE","Write a function that returns the largest number in a list.","def largest(nums):\n    return max(nums)","","4"),
("DSA01","DSA","MCQ","Which data structure follows FIFO?","Queue","Stack|Queue|Tree|Graph","1"),
("DSA02","DSA","MCQ","Binary search on a sorted array has which time complexity?","O(log n)","O(n)|O(log n)|O(n log n)|O(1)","1"),
("DSA03","DSA","SHORT","What is the difference between a stack and a queue?","A stack uses LIFO; a queue uses FIFO.","","3"),
("DSA04","DSA","CODE","Write pseudocode to reverse a string.","return text[::-1]","", "4"),
("DB01","DBMS","MCQ","Which SQL command retrieves rows?","SELECT","GET|FETCH|SELECT|OPEN","1"),
("DB02","DBMS","MCQ","A primary key must be:","Unique and not NULL","Duplicated|Unique and not NULL|Only numeric|Optional","1"),
("DB03","DBMS","SHORT","What is database normalization and why is it used?","Organising tables to reduce redundancy and improve data integrity.","","3"),
("DB04","DBMS","CODE","Write SQL to select employees with salary greater than 50000.","SELECT * FROM employees WHERE salary > 50000;","","4"),
("OS01","OS","MCQ","Which is responsible for process scheduling?","Operating system","Compiler|Operating system|Browser|Database","1"),
("OS02","OS","MCQ","A deadlock requires how many Coffman conditions?","Four","Two|Three|Four|Five","1"),
("OS03","OS","SHORT","Explain the difference between a process and a thread.","A process is an executing program with its own address space; threads are execution paths within a process that share resources.","","3"),
("OS04","OS","CODE","Write a short Python example that safely opens and reads a text file.","with open('file.txt', encoding='utf-8') as f:\n    content = f.read()","","4"),
("CN01","Computer Networks","MCQ","Which protocol provides reliable, ordered delivery?","TCP","UDP|IP|TCP|ARP","1"),
("CN02","Computer Networks","MCQ","DNS is primarily used to:","Translate domain names to IP addresses","Encrypt files|Translate domain names to IP addresses|Assign MAC addresses|Route packets","1"),
("CN03","Computer Networks","SHORT","What is the difference between TCP and UDP?","TCP is connection-oriented and reliable; UDP is connectionless with lower overhead and no delivery guarantee.","","3"),
("CN04","Computer Networks","CODE","Write a Python expression to check whether an IPv4 address string has four dot-separated parts.","len(ip.split('.')) == 4","","4"),
("Aptitude01","Aptitude","MCQ","A product costs 800 and is discounted by 10%. What is the sale price?","720","700|720|740|780","1"),
("Aptitude02","Aptitude","MCQ","If 5 workers finish a task in 6 days, how many worker-days are needed?","30","11|25|30|36","1"),
("Aptitude03","Aptitude","SHORT","A train travels 150 km in 3 hours. Show how you calculate its average speed.","Average speed = distance/time = 150/3 = 50 km/h.","","3"),
("Aptitude04","Aptitude","CODE","Write a Python expression to determine whether an integer n is even.","n % 2 == 0","","4"),
("JavaScript01","JavaScript","MCQ","Which keyword declares a block-scoped variable that can be reassigned?","let","var|let|const|static","1"),
("JavaScript02","JavaScript","MCQ","What does JSON.parse() do?","Converts JSON text into a JavaScript value","Converts object to JSON text|Converts JSON text into a JavaScript value|Validates HTML|Sends HTTP request","1"),
("JavaScript03","JavaScript","SHORT","Explain the purpose of async/await in JavaScript.","It provides readable syntax for working with promises and asynchronous operations.","","3"),
("JavaScript04","JavaScript","CODE","Write a JavaScript arrow function that doubles a number x.","const double = x => x * 2;","","4"),
("SE01","Software Engineering","MCQ","What is the main purpose of version control?","Track and manage changes to files and code","Compile code|Track and manage changes to files and code|Host databases|Design UI","1"),
("SE02","Software Engineering","SHORT","Why is modular design useful in software projects?","It separates responsibilities, improves maintainability, testing and reuse.","","3")
]
def public_question(q):
    qid,cat,typ,prompt,answer,options,marks=q
    return {"question_id":qid,"category":cat,"type":typ,"prompt":prompt,
      "options":options.split("|") if options else [],"marks":float(marks)}

def evaluate(qid, answer):
    q=next((x for x in QUESTIONS if x[0]==qid),None)
    if not q: raise ValueError("Unknown question.")
    _,cat,typ,prompt,expected,options,marks=q
    max_marks=float(marks); text=str(answer or "").strip()
    if not text: return {"score":0,"max_score":max_marks,"feedback":"No answer was submitted."}
    if typ=="MCQ":
        ok=text.casefold()==expected.casefold()
        return {"score":max_marks if ok else 0,"max_score":max_marks,
                "feedback":"Correct." if ok else f"Not quite. Correct answer: {expected}."}
    prompt_eval=f"""Evaluate this student response fairly. Return ONLY JSON with keys score (number), feedback (string), strengths (array), improvements (array). Maximum score: {max_marks}. Award partial credit. Do not reward irrelevant content.
Question: {prompt}
Expected answer / reference solution: {expected}
Student answer: {text}"""
    try:
        raw=generate(prompt_eval, system="You are a fair educational assessor. Be concise, evidence-based and never invent student work.")
        match=re.search(r"\{.*\}",raw,re.S)
        data=json.loads(match.group(0)) if match else {}
        score=max(0,min(max_marks,float(data.get("score",0))))
        return {"score":score,"max_score":max_marks,"feedback":str(data.get("feedback","Reviewed by AI.")),
                "strengths":data.get("strengths",[]),"improvements":data.get("improvements",[]),"evaluation":"ollama"}
    except Exception:
        # Transparent fallback: keyword rubric, not a claim of LLM evaluation.
        words=set(re.findall(r"[a-zA-Z_]+",text.lower()))
        expected_words=set(re.findall(r"[a-zA-Z_]+",expected.lower()))
        overlap=len(words & expected_words)/max(1,len(expected_words))
        score=round(max_marks*min(1,overlap*1.35),1)
        return {"score":score,"max_score":max_marks,
          "feedback":"Local AI was unavailable; provisional rubric-based score shown. Start Ollama for semantic AI evaluation.",
          "evaluation":"rubric_fallback"}
