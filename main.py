import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

# Load environment variables
load_dotenv()

# Gemini Client
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# FastAPI App
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent / "frontend"

# Simple in-memory chat storage
chat_memory = {}

# Request body schema
class ChatRequest(BaseModel):
    session_id: str
    message: str

@app.get("/health")
async def health():
    return {"status": "running"}


@app.post("/chat")
async def chat(payload: ChatRequest):
    session_id = payload.session_id
    message = payload.message

    # Create session if it doesn't exist
    if session_id not in chat_memory:
        chat_memory[session_id] = []

    # Store user message
    chat_memory[session_id].append(
        {
            "role": "user",
            "content": message
        }
    )

    def generate():

        # Convert chat history into a prompt
        history = "\n".join(
            f"{msg['role']}: {msg['content']}"
            for msg in chat_memory[session_id]
        )

        prompt = f"""
You are a helpful AI assistant.

Conversation History:

{history}

Assistant:
"""

        assistant_text = ""

        try:
            response = client.models.generate_content_stream(
                model="gemini-2.5-flash",
                contents=prompt
            )

            for chunk in response:

                if hasattr(chunk, "text") and chunk.text:
                    assistant_text += chunk.text
                    yield chunk.text

            # Save assistant response to memory
            chat_memory[session_id].append(
                {
                    "role": "assistant",
                    "content": assistant_text
                }
            )

        except Exception as e:
            yield f"\n\nError: {str(e)}"

    return StreamingResponse(
        generate(),
        media_type="text/plain"
    )


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")