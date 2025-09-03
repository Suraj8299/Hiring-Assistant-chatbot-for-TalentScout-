import os
import json
import time
import hashlib
import datetime as dt
from typing import List, Dict, Any

import streamlit as st
import requests

from prompts import SYSTEM_PROMPT, make_question_prompt
from utils import (
    generate_llm_response,
    validate_email,
    validate_phone,
    fallback_response,
    simple_sentiment_score,
    anonymize_value,
)

APP_NAME = "TalentScout • Hiring Assistant"
END_KEYWORDS = {"quit", "exit", "bye", "thank you", "end", "stop"}

st.set_page_config(page_title=APP_NAME, page_icon="🧭", layout="centered")

# ----------------------- Sidebar -----------------------
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    model_provider = st.selectbox("LLM provider", ["OpenAI (GPT-4/4o/3.5)", "Rule-based (offline demo)"])
    st.caption(
        "Tip: Use the offline demo if you don't have an API key. For production, set OPENAI_API_KEY in your environment."
    )
    st.divider()
    st.markdown("### 🌐 Language")
    ui_lang = st.selectbox("Interface language", ["English", "Hindi"])
    st.caption("Experimental multilingual support. The bot will attempt to respond in your selected language.")
    st.divider()
    st.markdown("### 🔒 Privacy & Backend")
    st.caption("We store simulated/anonymized data locally and (optionally) send to backend API.")
    backend_toggle = st.checkbox("Enable backend storage (requires backend running at http://127.0.0.1:8000)", value=False)

# ----------------------- Header -----------------------
st.markdown(f"# 🧭 {APP_NAME}")
st.write(
    "Hello! I'm your assistant for initial candidate screening. "
    "I'll collect your details and ask a few tech questions based on your stack."
)

# ----------------------- Session State -----------------------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "candidate" not in st.session_state:
    st.session_state.candidate = {}
if "asked_questions" not in st.session_state:
    st.session_state.asked_questions = []
if "conversation_over" not in st.session_state:
    st.session_state.conversation_over = False

def add_message(role: str, content: str) -> None:
    st.session_state.messages.append({"role": role, "content": content})

def language_prefix(text_en: str, text_hi: str) -> str:
    return text_hi if ui_lang == "Hindi" else text_en

# ----------------------- Greeting -----------------------
if not st.session_state.messages:
    greet = language_prefix(
        "👋 Hi! Let's start with a few details.",
        "👋 नमस्ते! चलिए कुछ विवरणों से शुरू करते हैं।",
    )
    add_message("assistant", greet)

# ----------------------- Candidate Details Form -----------------------
with st.form("candidate_form", clear_on_submit=False):
    st.markdown("### 🧾 Candidate Details")
    full_name = st.text_input(language_prefix("Full Name", "पूरा नाम"))
    email = st.text_input("Email")
    phone = st.text_input(language_prefix("Phone Number", "फ़ोन नंबर"))
    years_exp = st.number_input(language_prefix("Years of Experience", "अनुभव (वर्ष)"), min_value=0.0, step=0.5)
    desired_positions = st.text_input(language_prefix("Desired Position(s) (comma-separated)", "इच्छित पद (कॉमा से अलग)"))
    location = st.text_input(language_prefix("Current Location", "वर्तमान स्थान"))
    tech_stack = st.text_area(
        language_prefix("Tech Stack (e.g., Python, Django, React, MySQL)", "टेक स्टैक (जैसे Python, Django, React, MySQL)")
    )

    submitted = st.form_submit_button(language_prefix("Save Details", "विवरण सहेजें"))
    if submitted:
        errors = []
        if not full_name.strip():
            errors.append(language_prefix("Name is required.", "नाम अनिवार्य है।"))
        if not validate_email(email):
            errors.append(language_prefix("Please enter a valid email.", "कृपया मान्य ईमेल दर्ज करें।"))
        if not validate_phone(phone):
            errors.append(language_prefix("Please enter a valid phone number.", "कृपया मान्य फ़ोन नंबर दर्ज करें।"))
        if not tech_stack.strip():
            errors.append(language_prefix("Please specify your tech stack.", "कृपया अपना टेक स्टैक बताएं।"))

        if errors:
            for e in errors:
                st.error(e)
        else:
            st.success(language_prefix("Details saved.", "विवरण सहेजे गए।"))
            st.session_state.candidate = {
                "full_name": full_name.strip(),
                "email": email.strip(),
                "phone": phone.strip(),
                "years_experience": years_exp,
                "desired_positions": [p.strip() for p in desired_positions.split(",") if p.strip()],
                "location": location.strip(),
                "tech_stack": [t.strip() for t in tech_stack.split(",") if t.strip()],
                "lang": ui_lang,
            }
            add_message(
                "assistant",
                language_prefix(
                    "Great! I'll now generate a few technical questions based on your stack. You can also chat below.",
                    "बहुत बढ़िया! अब मैं आपके स्टैक के आधार पर कुछ तकनीकी प्रश्न तैयार करूँगा। आप नीचे चैट भी कर सकते हैं।",
                ),
            )

# ----------------------- Generate Questions -----------------------
if st.session_state.candidate.get("tech_stack"):
    techs = st.session_state.candidate["tech_stack"]
    st.markdown(language_prefix("### ❓ Technical Questions", "### ❓ तकनीकी प्रश्न"))
    with st.spinner(language_prefix("Generating questions...", "प्रश्न बनाए जा रहे हैं...")):
        prompt = make_question_prompt(st.session_state.candidate)
        questions = generate_llm_response(
            model_provider=model_provider,
            system_prompt=SYSTEM_PROMPT(ui_lang),
            user_prompt=prompt,
            seed=42,
        )
    # Ensure list of strings
    if isinstance(questions, list):
        qlist = questions
    else:
        # try parsing if JSON-like
        try:
            parsed = json.loads(questions)
            qlist = parsed if isinstance(parsed, list) else [str(parsed)]
        except Exception:
            # fallback: splitlines
            qlist = [q.strip("- ").strip() for q in str(questions).split("\n") if q.strip()]

    # De-duplicate and cap to 8
    seen = set()
    final_qs = []
    for q in qlist:
        if q and q not in seen:
            seen.add(q)
            final_qs.append(q)
        if len(final_qs) >= 8:
            break

    if not final_qs:
        final_qs = fallback_response(techs)

    # Display questions
    for idx, q in enumerate(final_qs, start=1):
        st.write(f"**Q{idx}.** {q}")
    st.session_state.asked_questions = final_qs

# ----------------------- Chat Interface -----------------------
st.markdown(language_prefix("### 💬 Chat", "### 💬 चैट"))

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])

if not st.session_state.conversation_over:
    user_input = st.chat_input(
        language_prefix("Type your message (say 'end' to finish)...", "अपना संदेश लिखें (समाप्त करने के लिए 'end' लिखें)...")
    )
    if user_input:
        with st.chat_message("user"):
            st.write(user_input)
        add_message("user", user_input)

        # End-of-conversation detection
        if any(word in user_input.strip().lower() for word in END_KEYWORDS):
            with st.chat_message("assistant"):
                st.write(language_prefix("Thanks! We will get back to you shortly.", "धन्यवाद! हम आपसे जल्द ही संपर्क करेंगे।"))
            add_message("assistant", language_prefix("Thanks! We will get back to you shortly.", "धन्यवाद! हम आपसे जल्द ही संपर्क करेंगे।"))
            st.session_state.conversation_over = True
        else:
            # Sentiment and response generation
            sentiment = simple_sentiment_score(user_input)
            sentiment_note = (
                language_prefix(f"(noted sentiment: {sentiment:+.2f})", f"(भाव: {sentiment:+.2f})")
                if sentiment is not None
                else ""
            )

            user_prompt = f"User said: {user_input}\nContext questions: {st.session_state.asked_questions}"
            reply = generate_llm_response(
                model_provider=model_provider,
                system_prompt=SYSTEM_PROMPT(ui_lang),
                user_prompt=user_prompt,
                seed=11,
            )

            with st.chat_message("assistant"):
                st.write(str(reply))
                if sentiment_note:
                    st.caption(sentiment_note)
            add_message("assistant", str(reply))

# ----------------------- Persist (Backend + Local Anonymized Backup) -----------------------
def persist_candidate(candidate: Dict[str, Any], use_backend: bool = False) -> None:
    if not candidate:
        return

    # Local anonymized backup (unchanged)
    path = os.path.join("simulated_data", "candidates.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    salt = os.environ.get("ANON_SALT", "tscout_salt_v1")
    anon = {
        "full_name": candidate.get("full_name", ""),
        "email_hash": anonymize_value(candidate.get("email", ""), salt),
        "phone_hash": anonymize_value(candidate.get("phone", ""), salt),
        "years_experience": candidate.get("years_experience", 0),
        "desired_positions": candidate.get("desired_positions", []),
        "location": candidate.get("location", ""),
        "tech_stack": candidate.get("tech_stack", []),
        "lang": candidate.get("lang", "English"),
        "timestamp": dt.datetime.utcnow().isoformat() + "Z",
    }
    data = []
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = []
    data.append(anon)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    # Send to backend if requested
    if use_backend:
        try:
            backend_url = os.environ.get("TS_BACKEND_URL", "http://127.0.0.1:8000/candidates")
            resp = requests.post(backend_url, json=candidate, timeout=5)
            if resp.status_code == 200 or resp.status_code == 201:
                st.success("Candidate saved to backend ✅")
            else:
                st.warning(f"Backend returned: {resp.status_code} - {resp.text}")
        except Exception as e:
            st.error(f"Could not reach backend: {e}")

# Save on every run if details exist
if st.session_state.candidate:
    persist_candidate(st.session_state.candidate, use_backend=backend_toggle)

st.divider()
st.markdown(
    language_prefix(
        "Need to end? Type **end** or **bye**. Thanks for trying the TalentScout Assistant!",
        "समाप्त करना चाहते हैं? **end** या **bye** लिखें। TalentScout सहायक आज़माने के लिए धन्यवाद!",
    )
)

