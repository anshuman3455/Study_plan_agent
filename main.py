import time
from fastapi import FastAPI, UploadFile, File, HTTPException
from processor import (
    extract_text, extract_topics, evaluate_importance,
    create_schedule, generate_questions_batch, generate_recommendations
)

app = FastAPI(
    title="AI Study Planner — Groq Agent",
    description="Upload a syllabus PDF and get a 30-day AI study plan.",
    version="3.0.0",
)


@app.get("/")
def read_root():
    return {
        "message": "AI Study Planner API is running!",
        "usage": "Go to /docs and POST a PDF to /study-plan",
        "model": "llama-3.1-8b-instant via Groq",
        "expected_time": "30–45 seconds",
    }


@app.post("/study-plan")
async def study_plan(file: UploadFile = File(...)):
    t_start = time.time()

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    print("[1/5] Extracting PDF text...")
    text = extract_text(file.file)
    if not text.strip():
        raise HTTPException(status_code=422, detail="Could not extract text. Make sure the PDF is not scanned/image-only.")

    print("[2/5] Extracting topics...")
    topics = extract_topics(text)
    if not topics:
        raise HTTPException(status_code=422, detail="No topics found in the syllabus.")

    print("[3/5] Evaluating importance...")
    scores = evaluate_importance(topics)

    print("[4/5] Building 30-day schedule...")
    schedule, plan = create_schedule(scores)

    print("[5/5] Generating questions & recommendations...")
    questions   = generate_questions_batch(topics)
    recommendations = generate_recommendations(topics, scores)

    elapsed = round(time.time() - t_start, 1)
    print(f"[Done] Completed in {elapsed}s")

    return {
        "status": "success",
        "time_taken_seconds": elapsed,
        "topics_found": len(topics),
        "topics": topics,
        "importance_scores": scores,
        "30_day_plan": plan,
        "questions": questions,
        "recommendations": recommendations,
    }