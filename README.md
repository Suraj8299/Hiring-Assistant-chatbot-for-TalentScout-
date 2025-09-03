# TalentScout • Hiring Assistant (Streamlit + FastAPI + MySQL)

This full project includes both the Streamlit frontend and the FastAPI backend using MySQL for storage.

## Setup

1. Install MySQL (if not already). Start MySQL server.
2. (Optional) Create database manually or let the app create it:
   ```sql
   CREATE DATABASE talentscout;
   ```
3. Export DB credentials (recommended):
   ```bash
   export DB_USER=root
   export DB_PASSWORD=yourpass
   export DB_HOST=localhost
   export DB_NAME=talentscout
   ```
4. Create & activate virtualenv:
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
   ```
5. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
6. Start the backend (in one terminal):
   ```bash
   uvicorn backend:app --reload --port 8000
   ```
7. Start the frontend (in another terminal):
   ```bash
   streamlit run app.py
   ```
8. In the Streamlit UI, check "Enable backend storage" in the sidebar to send candidate data to MySQL.

## How to view stored data
- Use the API: open http://127.0.0.1:8000/candidates to see JSON of stored rows.
- Use MySQL client: `SELECT * FROM candidates;`

## Notes
- For production, secure DB credentials and enforce API authentication.

