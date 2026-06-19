# Streaming Chatbot API

A lightweight FastAPI service that exposes a session-based chat endpoint with **streaming responses**. The project includes two implementations—one powered by **Google Gemini** and one by **OpenAI**—so you can run either backend depending on which API key you have available.

Both versions maintain conversation history per session in memory and stream tokens to the client as they are generated.

---

## Features

- **Streaming responses** — tokens are sent incrementally via `StreamingResponse` (`text/plain`)
- **Session-based memory** — each `session_id` keeps its own conversation history for the lifetime of the server process
- **Two provider options** — Gemini (`main.py`) or OpenAI (`openAI.py`)
- **Web UI** — built-in chat frontend with live streaming (`frontend/`)

---

## Project Structure

```
chatbot/
├── frontend/     # Web chat UI (HTML, CSS, JS)
├── main.py       # Gemini implementation (POST /chat) + serves frontend
├── openAI.py     # OpenAI implementation (GET /chat)
├── requirements.txt
├── .env          # API keys (not committed to version control)
└── README.md
```

---

## Prerequisites

- **Python 3.10+**
- An API key for the provider you plan to use:
  - [Google AI Studio](https://aistudio.google.com/) — for Gemini
  - [OpenAI Platform](https://platform.openai.com/) — for GPT

---

## Installation

1. **Clone or navigate to the project directory**

   ```bash
   cd chatbot
   ```

2. **Create and activate a virtual environment** (recommended)

   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

   Or install manually:

   ```bash
   pip install fastapi uvicorn python-dotenv pydantic google-genai openai
   ```

   Install only what you need if you are running a single provider:

   ```bash
   # Gemini only
   pip install fastapi uvicorn python-dotenv pydantic google-genai

   # OpenAI only
   pip install fastapi uvicorn python-dotenv openai
   ```

4. **Configure environment variables**

   Create a `.env` file in the project root:

   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```

   > **Security:** Never commit `.env` to version control. Add it to `.gitignore` if you use Git.

---

## Running the Server

Start Uvicorn with the module that matches your provider.

### Option A — Google Gemini (`main.py`)

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Open the chat UI in your browser:

**http://localhost:8000**

| Item | Value |
|------|-------|
| Web UI | `http://localhost:8000` |
| Health check | `GET http://localhost:8000/health` |
| Chat endpoint | `POST http://localhost:8000/chat` |
| Model | `gemini-2.5-flash` |

**Request body (JSON):**

```json
{
  "session_id": "user-123",
  "message": "Hello, how are you?"
}
```

### Option B — OpenAI (`openAI.py`)

```bash
uvicorn openAI:app --reload --host 0.0.0.0 --port 8000
```

| Item | Value |
|------|-------|
| Health check | `GET http://localhost:8000/` |
| Chat endpoint | `GET http://localhost:8000/chat` |
| Model | `gpt-5` |

**Query parameters:**

| Parameter | Description |
|-----------|-------------|
| `session_id` | Unique identifier for the conversation |
| `message` | User message text |

---

## Frontend

The `frontend/` folder contains a single-page chat application served automatically by `main.py`.

**Features:**

- Real-time streaming display (tokens appear as they arrive)
- Session persistence via `localStorage` (survives page refresh)
- **New chat** button to start a fresh session
- Server connection status indicator
- Responsive layout for desktop and mobile

**Files:**

| File | Purpose |
|------|---------|
| `index.html` | Page structure |
| `styles.css` | Layout and theme |
| `app.js` | Streaming fetch logic and UI |

The UI calls `POST /chat` on the same origin, so no extra CORS setup is needed when using `main.py`. CORS is enabled for local development if you serve the frontend separately.

> The frontend is wired to the **Gemini backend** (`main.py`). For the OpenAI backend, use `curl` or adapt `app.js` to call `GET /chat` with query parameters.

---

## Testing the API

### Health check

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{"status":"running"}
```

### Chat — Gemini (streaming)

```bash
curl -N -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "demo-session", "message": "Explain recursion in one sentence."}'
```

### Chat — OpenAI (streaming)

```bash
curl -N "http://localhost:8000/chat?session_id=demo-session&message=Explain%20recursion%20in%20one%20sentence."
```

### Follow-up message (same session)

Re-use the same `session_id` to continue the conversation. History is stored in memory on the server.

```bash
curl -N -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "demo-session", "message": "Can you give a simple code example?"}'
```

---

## Streaming & Postman Note

This API returns a **streamed** `text/plain` response. Tokens are written to the connection as they are generated—not buffered and returned as a single JSON payload.

**Postman may not display streaming correctly.** Many GUI clients (including Postman) buffer the full response before showing it, which makes it look like nothing is happening until the stream completes—or may hide incremental output entirely.

For reliable streaming tests, use **bash and `curl`** with the `-N` (no-buffer) flag, as shown above. On Windows, Git Bash or WSL work well for the same commands.

Alternative tools that handle streaming properly:

- `curl -N` (recommended)
- HTTPie: `http --stream POST ...`
- A small script using `requests` with `stream=True` or the provider SDK directly

---

## API Reference

### `GET /health`

Returns server status. Used by the frontend connection indicator.

**Response:** `200 OK`

```json
{"status": "running"}
```

---

### Gemini — `POST /chat`

**Content-Type:** `application/json`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `session_id` | string | Yes | Conversation identifier |
| `message` | string | Yes | User message |

**Response:** `200 OK` — streamed plain text

On provider errors, the stream may include: `\n\nError: <message>`

---

### OpenAI — `GET /chat`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `session_id` | string | Yes | Conversation identifier |
| `message` | string | Yes | User message |

**Response:** `200 OK` — streamed plain text

---

## How It Works

```mermaid
sequenceDiagram
    participant Client
    participant FastAPI
    participant Memory as chat_memory
    participant LLM as Gemini / OpenAI

    Client->>FastAPI: Request (session_id + message)
    FastAPI->>Memory: Append user message
    FastAPI->>LLM: Stream generation request
    loop Each token
        LLM-->>FastAPI: Token chunk
        FastAPI-->>Client: Stream token (text/plain)
    end
    FastAPI->>Memory: Append full assistant reply
```

1. The client sends a message with a `session_id`.
2. The server loads or creates a session in `chat_memory`.
3. The user message is appended to the session history.
4. The full history is sent to the LLM with streaming enabled.
5. Each token is yielded to the client immediately.
6. After the stream finishes, the complete assistant reply is saved to memory.

---

## Session Memory

Conversation history is stored in an **in-memory Python dictionary** (`chat_memory`). Implications:

- History is **lost when the server restarts**
- Sessions are **not shared** across multiple worker processes
- For production use, replace in-memory storage with Redis, a database, or another persistent store

---

## Configuration

| Variable | Used by | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | `main.py` | Google Gemini API key |
| `OPENAI_API_KEY` | `openAI.py` | OpenAI API key |

Models are set in code:

- Gemini: `gemini-2.5-flash` in `main.py`
- OpenAI: `gpt-5` in `openAI.py`

Change the `model=` argument in the respective file to use a different model.

---

## Troubleshooting

| Issue | Likely cause | Fix |
|-------|--------------|-----|
| `401` / auth errors | Missing or invalid API key | Check `.env` and restart the server |
| Empty response in Postman | Client buffering | Test with `curl -N` instead |
| History not persisting | In-memory storage | Expected; restart clears sessions |
| Module not found | Missing packages | Re-run `pip install` for your provider |
| Port already in use | Another process on `8000` | Use `--port 8080` or stop the other process |

---

## Development

Run with auto-reload during development:

```bash
uvicorn main:app --reload
```

Interactive API docs (Swagger UI) are available at:

- **http://localhost:8000/docs**
- **http://localhost:8000/redoc**

> Swagger UI may also buffer streaming responses in the browser. Use `curl -N` to verify true streaming behavior.

---

## License

This project is provided as-is for learning and development purposes.
