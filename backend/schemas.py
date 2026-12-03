from pydantic import BaseModel, Field
from typing import Optional, List

class StudentIn(BaseModel):
    full_name:str=Field(min_length=2,max_length=120)
    email:Optional[str]=None
    college:Optional[str]=None
    branch:Optional[str]=None
    cgpa:float=Field(default=0,ge=0,le=10)
    graduation_year:Optional[int]=None
    career_goal:Optional[str]=None

class ProfileIn(StudentIn):
    skills:List[str]=[]
    programming_level:str="Beginner"
    projects:List[str]=[]
    certifications:List[str]=[]
    interests:List[str]=[]
    soft_skills:List[str]=[]

class AssessmentStart(BaseModel):
    student_id:int
    total_questions:int=30
    duration_minutes:int=25
    categories:List[str]=["Python","DSA","DBMS","OS","Computer Networks","Aptitude","JavaScript","Software Engineering"]

class AnswerIn(BaseModel):
    question_id:str
    answer:str=Field(max_length=12000)

class InterviewStart(BaseModel):
    student_id:int
    interview_type:str="Complete"

class InterviewAnswer(BaseModel):
    question_id:str
    answer:str=Field(min_length=1,max_length=12000)
