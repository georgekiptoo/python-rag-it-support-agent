from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from ai_agent import run_support_agent
from pydantic import field_validator

app = FastAPI(title="AI IT Support Agent API")
class SupportRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value):
        if not value.strip():
            raise ValueError("Question cannot be empty or contain only spaces.")
        return value

@app.get("/")
def home():
    return {"message": "AI IT Support Agent API is running"}

@app.post("/support")
def receive_support_request(request: SupportRequest):
    try:
        result = run_support_agent(request.question)
        return result

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing your support request."
        )