import os
import re
import json
import random
import hashlib
from typing import Any, Dict, List, Optional

# --------------- Validation ---------------
def validate_email(email: str) -> bool:
    if not email or "@" not in email:
        return False
    pattern = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    return re.match(pattern, email) is not None

def validate_phone(phone: str) -> bool:
    if not phone:
        return False
    digits = re.sub(r"\D", "", phone)
    return 7 <= len(digits) <= 15

# --------------- Privacy ---------------
def anonymize_value(value: str, salt: str) -> str:
    return hashlib.sha256((salt + str(value)).encode("utf-8")).hexdigest()

# --------------- Offline fallback (rule-based) ---------------
TEMPLATES = {
    "python": [
        "Explain the difference between a list and a tuple. When would you use each?",
        "What is a generator in Python and why is it useful? Show a short example.",
        "How does GIL affect multi-threading? When would multiprocessing be better?",
        "What are decorators? Write a simple timing decorator."
    ],
    "django": [
        "Describe Django's MVT architecture. How do Models differ from Forms?",
        "How do you optimize Django ORM queries? Provide examples of select_related/prefetch_related.",
        "How would you implement authentication and permission checks in Django REST Framework?",
    ],
    "react": [
        "Explain the difference between state and props. When should each be used?",
        "What are React hooks? Show useEffect for fetching data with cleanup.",
        "How would you optimize re-renders in a large React app?",
    ],
    "mysql": [
        "Explain normalization. When is denormalization acceptable?",
        "Difference between INNER JOIN and LEFT JOIN with a short example query.",
        "How would you index a table for faster filtering on two columns?",
    ],
    "javascript": [
        "Explain event loop and microtask vs macrotask queues.",
        "How does 'this' binding work? Contrast arrow vs function.",
        "What is debouncing vs throttling? Provide short code snippets.",
    ],
    "java": [
        "Explain inheritance vs composition with examples.",
        "How does the JVM manage memory (heap vs stack, GC)?",
        "What are the differences between ArrayList and LinkedList? When to use each?",
    ],
    "sql": [
        "What are window functions? Provide an example with ROW_NUMBER.",
        "Explain transaction isolation levels and a use case for each.",
        "How would you detect and fix an N+1 query problem?",
    ]
}

def rule_based_questions(techs: List[str]) -> List[str]:
    pool: List[str] = []
    for t in techs:
        key = t.strip().lower()
        key = {
            "postgres": "mysql",
            "postgresql": "mysql",
            "ts": "javascript",
            "node": "javascript",
        }.get(key, key)
        pool.extend(TEMPLATES.get(key, [
            f"What are best practices when working with {t}?",
            f"How would you test and deploy a service written using {t}?"
        ]))
    random.shuffle(pool)
    return pool[:8] if pool else [
        "Describe a challenging technical problem you solved recently and your approach.",
        "How do you ensure code quality and readability in collaborative projects?"
    ]

# --------------- Sentiment (simple heuristic) ---------------
POSITIVE = {"great", "good", "thanks", "thank you", "awesome", "perfect", "cool", "love", "happy"}
NEGATIVE = {"angry", "upset", "bad", "hate", "sad", "frustrated", "annoyed", "terrible", "issue", "problem"}

def simple_sentiment_score(text: str) -> Optional[float]:
    if not text:
        return None
    t = text.lower()
    score = 0
    for p in POSITIVE:
        if p in t:
            score += 1
    for n in NEGATIVE:
        if n in t:
            score -= 1
    return float(score)

# --------------- LLM Adapter ---------------
def generate_llm_response(model_provider: str, system_prompt: str, user_prompt: str, seed: int = 0) -> Any:
    random.seed(seed)

    if model_provider.startswith("OpenAI"):
        try:
            import openai
            api_key = os.getenv("OPENAI_API_KEY", "")
            if not api_key:
                raise RuntimeError("OPENAI_API_KEY not set")
            openai.api_key = api_key

            try:
                from openai import OpenAI
                client = OpenAI(api_key=api_key)
                resp = client.chat.completions.create(
                    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.3,
                    seed=seed,
                )
                content = resp.choices[0].message.content.strip()
            except Exception:
                resp = openai.ChatCompletion.create(
                    model=os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.3,
                )
                content = resp["choices"][0]["message"]["content"].strip()

            if content.startswith("["):
                try:
                    return json.loads(content)
                except Exception:
                    return content
            return content
        except Exception:
            pass

    # Offline fallback
    if "Generate a JSON array" in user_prompt and "Tech stack" in user_prompt:
        stack_line = next((line for line in user_prompt.splitlines() if line.lower().startswith("tech stack")), "")
        techs = []
        if ":" in stack_line:
            techs = [t.strip() for t in stack_line.split(":", 1)[1].split(",") if t.strip()]
        return rule_based_questions(techs)

    return "Thanks for the update! Noted. Do you want to proceed or have any questions for me?"

# --------------- Fallback content ---------------
def fallback_response(techs: List[str]) -> List[str]:
    if not techs:
        return [
            "Describe a recent project you worked on and the biggest technical challenge you solved.",
            "How do you approach debugging complex issues? Walk through your process."
        ]
    return rule_based_questions(techs)

