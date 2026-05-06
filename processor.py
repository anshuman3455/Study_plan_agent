import pdfplumber
import json
import re
from groq import Groq


GROQ_API_KEY = "Your groq key"

client = Groq(api_key=GROQ_API_KEY)
GROQ_MODEL = "llama-3.1-8b-instant"

MAX_PDF_CHARS = 3000
MAX_TOPICS    = 8


def extract_text(file_stream) -> str:
    text = ""
    try:
        with pdfplumber.open(file_stream) as pdf:
            for page in pdf.pages[:10]:          # First 10 pages only
                t = page.extract_text()
                if t:
                    text += t + "\n"
                if len(text) > 5000:
                    break
    except Exception as e:
        print(f"[extract_text] Error: {e}")
        return ""
    return text.strip()


def extract_topics(text: str) -> list[str]:
    prompt = f"""Extract the top {MAX_TOPICS} study topics from this syllabus.
Return ONLY a JSON array of strings. No markdown. No explanation.
Example: ["Topic A", "Topic B"]

Syllabus:
{text[:MAX_PDF_CHARS]}
"""
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2, max_tokens=400,
    )
    raw = resp.choices[0].message.content.strip()
    match = re.search(r'\[.*?\]', raw, re.DOTALL)
    if match:
        try:
            topics = json.loads(match.group())
            return [t.strip() for t in topics if isinstance(t, str)][:MAX_TOPICS]
        except json.JSONDecodeError:
            pass
    lines = [l.strip().strip('"-,') for l in raw.splitlines() if l.strip()]
    return [l for l in lines if 3 < len(l) < 100][:MAX_TOPICS]


def evaluate_importance(topics: list[str]) -> dict:
    topics_str = "\n".join(f"- {t}" for t in topics)
    prompt = f"""Rate each topic's exam importance 1-10.
Return ONLY a JSON object. No markdown. No explanation.
Example: {{"Topic A": 9, "Topic B": 6}}

Topics:
{topics_str}
"""
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1, max_tokens=300,
    )
    raw = resp.choices[0].message.content.strip()
    raw = re.sub(r"```(?:json)?", "", raw).strip("` \n")
    match = re.search(r'\{.*?\}', raw, re.DOTALL)
    if match:
        try:
            scores = json.loads(match.group())
            return {t: int(scores.get(t, 5)) for t in topics}
        except (json.JSONDecodeError, ValueError):
            pass
    return {t: 5 for t in topics}


def create_schedule(scores: dict, total_days: int = 30) -> tuple:
    total_score = sum(scores.values()) or 1
    plan, schedule = [], {}
    day = 1
    for topic, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        days_allocated = max(1, round((score / total_score) * total_days))
        schedule[topic] = days_allocated
        for _ in range(days_allocated):
            if day <= total_days:
                plan.append(f"Day {day}: {topic}")
                day += 1
    while day <= total_days:
        plan.append(f"Day {day}: Revision & Practice Tests")
        day += 1
    return schedule, plan


def generate_questions_batch(topics: list[str]) -> dict:
    topics_str = "\n".join(f"- {t}" for t in topics)
    prompt = f"""Generate exactly 3 exam questions for EACH topic below.
Return ONLY a JSON object. Keys = topic names, values = array of 3 questions.
No markdown. No explanation.

Example:
{{
  "Topic A": ["Q1?", "Q2?", "Q3?"],
  "Topic B": ["Q1?", "Q2?", "Q3?"]
}}

Topics:
{topics_str}
"""
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4, max_tokens=1000,
    )
    raw = resp.choices[0].message.content.strip()
    raw = re.sub(r"```(?:json)?", "", raw).strip("` \n")
    match = re.search(r'\{.*\}', raw, re.DOTALL)
    if match:
        try:
            result = json.loads(match.group())
            for t in topics:
                if t not in result:
                    result[t] = [f"What is {t}?", f"Explain {t}.", f"Applications of {t}?"]
            return result
        except json.JSONDecodeError:
            pass
    return {t: [f"What is {t}?", f"Explain {t}.", f"Applications of {t}?"] for t in topics}


def generate_recommendations(topics: list[str], scores: dict) -> list[str]:
    top = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:4]
    top_str = ", ".join(t for t, _ in top)
    prompt = f"""Give 5 short actionable study tips for topics: {top_str}.
Return ONLY a JSON array of 5 strings. No markdown.
"""
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5, max_tokens=300,
    )
    raw = resp.choices[0].message.content.strip()
    match = re.search(r'\[.*?\]', raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return [
        "Start with the highest-scored topics",
        "Practice 10 questions daily",
        "Do weekly revision every Sunday",
        "Take mock tests in the last 5 days",
        "Focus extra time on weak areas",
    ]