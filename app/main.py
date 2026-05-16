from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Literal, Optional
from contextlib import asynccontextmanager
import asyncio
from app import retriever
from app.agent import get_reply

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize retriever on startup
    retriever.init_retriever()
    yield

app = FastAPI(lifespan=lifespan)

# CORS middleware allowing all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)

class ChatRequest(BaseModel):
    messages: List[Message]

class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str

class ChatResponse(BaseModel):
    reply: str
    recommendations: List[Recommendation]
    end_of_conversation: bool

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    messages = request.messages

    if not messages:
        raise HTTPException(status_code=400, detail="Messages must be a non-empty list.")

    if len(messages) > 8:
        raise HTTPException(status_code=400, detail="Maximum 8 messages total exceeded.")

    if messages[-1].role != "user":
        raise HTTPException(status_code=400, detail="The last message must have role 'user'.")

    # Convert Pydantic models to dicts
    messages_dicts = [{"role": msg.role, "content": msg.content} for msg in messages]

    try:
        # Call agent with 25 second timeout
        response = await asyncio.wait_for(get_reply(messages_dicts), timeout=25.0)
        return response
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Agent timed out. Please try again.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)
