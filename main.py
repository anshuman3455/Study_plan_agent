from fastapi import FastAPI, UploadFile, File
from Agent_pdf.Study_plan_agent.processor import (
    extract_text, extract_topics, evaluate_importance, 
    create_schedule, generate_questions
)

app = FastAPI(title="AI Study Planner (Non-LLM)")

@app.get("/")
def read_root():
    return {"message": "Welcome to the Study Plan API. Post a PDF to /study-plan"}

@app.post("/study-plan")
async def study_plan(file: UploadFile = File(...)):
    text = extract_text(file.file)

    if not text.strip():
        return {"error": "Could not extract text from PDF"}

    topics = extract_topics(text)
    scores = evaluate_importance(topics)
    schedule, plan = create_schedule(scores)
    
    return {
        "topics": topics,
        "importance_scores": scores,
        "30_day_plan": plan,
        "questions": {t: generate_questions(t) for t in topics},
        "recommendations": ["Revise weekly", "Practice daily", "Mock tests in last 5 days"]
    }