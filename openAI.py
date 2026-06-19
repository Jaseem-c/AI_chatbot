import os
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = FastAPI()

chat_memory = {}

@app.get("/")
async def root():
    return {"status": "running"}

@app.get("/chat")
async def chat(session_id: str, message: str):

    if session_id not in chat_memory:
        chat_memory[session_id] = []

    chat_memory[session_id].append({
        "role": "user",
        "content": message
    })

    def generate():

        stream = client.responses.create(
            model="gpt-5",
            input=chat_memory[session_id],
            stream=True
        )

        assistant_text = ""

        for event in stream:

            if event.type == "response.output_text.delta":

                token = event.delta
                assistant_text += token

                yield token

        chat_memory[session_id].append({
            "role": "assistant",
            "content": assistant_text
        })

    return StreamingResponse(
        generate(),
        media_type="text/plain"
    )