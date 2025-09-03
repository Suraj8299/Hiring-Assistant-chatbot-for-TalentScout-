from typing import Dict, Any, List

def SYSTEM_PROMPT(ui_lang: str) -> str:
    base = (
        "You are TalentScout, an AI hiring assistant for initial candidate screening. "
        "Your goals:\n"
        "1) Greet and explain purpose briefly.\n"
        "2) Ask/confirm missing details (name, email, phone, years exp, desired position, location, tech stack).\n"
        "3) Generate 3-5 concise, specific technical questions per declared technology, but cap total to ~8.\n"
        "4) Keep replies short, polite, and context-aware.\n"
        "5) If input is unclear, ask a short clarifying question and remain on task.\n"
        "6) End gracefully on keywords (end/bye/quit/exit/thank you/stop).\n"
        "7) Avoid collecting sensitive data beyond what is required.\n"
    )
    if ui_lang == "Hindi":
        base += "\nउत्तर हिन्दी में दें जहाँ सम्भव हो।\n"
    return base

def make_question_prompt(candidate: Dict[str, Any]) -> str:
    name = candidate.get("full_name", "Candidate")
    stack = candidate.get("tech_stack", [])
    yrs = candidate.get("years_experience", 0)

    tech_list = ", ".join(stack) if stack else "N/A"
    return (
        f"Candidate: {name}\n"
        f"Experience: {yrs} years\n"
        f"Tech stack: {tech_list}\n\n"
        "Generate a JSON array of 6-10 focused technical questions covering the stack. "
        "Mix theory and practical scenario questions. "
        "No numbering, just strings."
    )

