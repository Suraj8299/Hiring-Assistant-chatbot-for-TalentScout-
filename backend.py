from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from typing import List
import uvicorn
from database import init_db, add_candidate, get_all_candidates

app = FastAPI(title="TalentScout Backend API (MySQL)")

# Initialize DB at startup
init_db()

class Candidate(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    years_experience: float
    desired_positions: List[str] = []
    location: str = ""
    tech_stack: List[str] = []
    lang: str = "English"

@app.post("/candidates", status_code=201)
def create_candidate(candidate: Candidate):
    try:
        add_candidate(candidate.dict())
        return {"message": "Candidate stored successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/candidates")
def list_candidates():
    return get_all_candidates()

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)

