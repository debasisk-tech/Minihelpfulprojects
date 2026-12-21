# Subsystem A: ShopSphere E-commerce Chatbot

React (Vite) frontend + FastAPI backend + Groq LLM. The "app under test" for the DeepEval framework.

![Chatbot architecture](../../assets/diagrams/01_chatbot_architecture.webp)

![ShopSphere chatbot UI](../../assets/screenshots/01_chatbot_ui.webp)

## Ports
| Service | Port |
|--------|------|
| FastAPI backend (also serves built `frontend/dist` at `/`) | 8201 |
| Vite dev server (optional hot-reload UI) | 5173 |

## Environment Setup
1. Copy `.env.sample` to `.env`:
   ```powershell
   copy .env.sample .env
   ```
2. Set `GROQ_API_KEY` (and `CHATBOT_MODEL`, e.g. `qwen/qwen3.8-27b`) in `.env`.
   *(Only `GROQ_API_KEY` is required—OpenAI and Confident AI keys are not used by this app.)*

## Run (Windows / Shared `.venv`)

### 1. Build the React frontend (so port `8201` serves the UI directly)
```powershell
cd frontend
npm install
npm run build
cd ..
```

### 2. Start the FastAPI server on port `8201`
```powershell
..\..\..\.venv\Scripts\python.exe -m uvicorn app:app --app-dir backend --port 8201 --env-file .env
```
Open <http://127.0.0.1:8201> (or <http://127.0.0.1:8201/docs> for Swagger API docs).

*(Optional: for frontend hot-reload during UI development, run `npm run dev` inside `frontend/` and open <http://localhost:5173>.)*

## API
- `GET /health`: status + active model (`groq_configured`)
- `POST /chat`: `{message, history?}` → `{reply, model, mode, usage}`
