import pdfplumber
import random

def extract_text(file_stream):
    text = ""
    try:
        with pdfplumber.open(file_stream) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    text += t + " "
    except Exception:
        return ""
    return text

def extract_topics(text):
    lines = text.split("\n")
    topics = []
    for line in lines:
        line = line.strip()
        if 5 < len(line) < 80:
            topics.append(line)
    topics = list(set(topics))
    return topics[:15]

def evaluate_importance(topics):
    scores = {}
    for t in topics:
        score = 1
        low_t = t.lower()
        if "introduction" in low_t: score += 1
        if "advanced" in low_t: score += 3
        if "welding" in low_t: score += 2
        score += random.randint(1, 3)
        scores[t] = score
    return scores

def create_schedule(scores, total_days=30):
    total_score = sum(scores.values())
    plan = []
    day = 1
    schedule = {}

    for topic, score in scores.items():
        days = max(1, int((score / total_score) * total_days))
        schedule[topic] = days
        for _ in range(days):
            if day <= total_days:
                plan.append(f"Day {day}: {topic}")
                day += 1
    return schedule, plan

def generate_questions(topic):
    return [f"What is {topic}?", f"Explain {topic}.", f"Applications of {topic}."]