import os
import secrets
import logging
from groq import APIError, RateLimitError
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from ai_agent import run_support_agent
from pydantic import field_validator

load_dotenv()

API_KEY = os.getenv("SUPPORT_API_KEY")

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
def receive_support_request(
    request: SupportRequest,
    x_api_key: str = Header(default="")
):
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="API key is not configured."
        )

    if not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key."
        )
    try:
        result = run_support_agent(request.question)
        return result

    except RateLimitError:
        raise HTTPException(
            status_code=429,
            detail="The AI service is busy. Please wait a minute and try again."
        )
    except APIError:
        logging.exception("Groq request failed")
        raise HTTPException(
            status_code=502,
            detail="The AI service is not available right now. Please try again later."
        )
    except Exception:
        logging.exception("Error processing support request")
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing your support request."
    )