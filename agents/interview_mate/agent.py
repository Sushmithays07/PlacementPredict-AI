import json, re
from ai.ollama_client import generate

QUESTIONS=[
{"id":"T1","category":"Technical","question":"Choose one project from your profile. Explain its architecture, your contribution and one technical challenge you solved."},
{"id":"T2","category":"Technical","question":"A web application becomes slow when many users access it. How would you investigate and improve its performance?"},
{"id":"H1","category":"HR","question":"Tell me about yourself and the kind of role you are preparing for."},
{"id":"H2","category":"HR","question":"Why should a team choose you for this opportunity?"},
{"id":"B1","category":"Behavioural","question":"Describe a time you faced a disagreement in a team. How did you handle it and what was the outcome?"},
{"id":"C1","category":"Communication","question":"Explain a technical concept you know well to a non-technical person in simple language."}
]
def evaluate_answer(question, answer):
    prompt=f"""Evaluate an interview answer. Return ONLY JSON with score from 0 to 10, feedback, strengths array, improvements array.
Assess relevance, clarity, structure, specificity and professionalism. Do not infer personality or confidence from text alone.
Category: {question['category']}
Question: {question['question']}
Answer: {answer}"""
    try:
        raw=generate(prompt,system="You are a constructive placement interviewer.")
        m=re.search(r"\{.*\}",raw,re.S); data=json.loads(m.group(0)) if m else {}
        return {"score":max(0,min(10,float(data.get("score",0)))),"feedback":str(data.get("feedback","Reviewed.")),
                "strengths":data.get("strengths",[]),"improvements":data.get("improvements",[]),"evaluation":"ollama"}
    except Exception:
        terms=len(re.findall(r"\w+",answer))
        score=min(6,round(terms/25,1))
        return {"score":score,"feedback":"Provisional length-and-structure feedback only. Start Ollama for semantic interview evaluation.",
                "strengths":["A response was provided."],"improvements":["Add a specific example, explain your action and state the outcome."],"evaluation":"fallback"}
