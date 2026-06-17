# backend/main.py

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.rag.rag_service import answer_with_rag
import logging


from starlette.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI()
log = logging.getLogger("chatbot.api")

app.add_middleware(
    CORSMiddleware,
    # TrustedHostMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    # allowed_hosts=["*"],
)

# -----------------------------
# Schemas
# -----------------------------
class ChatRequest(BaseModel):
    message: str
    user_name: str | None = None

class ChatResponse(BaseModel):
    reply: str


# -----------------------------
# Chat Endpoint
# -----------------------------
@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, session_id: str | None = Header(default=None)):
    """
    Main chat endpoint.
    Delegates to rag_service and normalizes response.
    """
    user_query = request.message

    # Call unified RAG service
    try:
        response = answer_with_rag(user_query, session_id=session_id, user_name=request.user_name)
    except Exception:
        log.exception("chat handler failed")
        return {"reply": "I'm sorry, I ran into an internal error. Please try again."}

    # Extract message from typed response
    if isinstance(response, dict):
        message = response.get("message", "I'm sorry, I couldn't process that.")
    elif isinstance(response, str):
        # Fallback for legacy string responses
        message = response
    else:
        message = "I'm sorry, I encountered an error."

    return {"reply": message}
