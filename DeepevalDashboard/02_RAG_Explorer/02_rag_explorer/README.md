# Subsystem B: RAG Explorer

A complete, locally-runnable RAG pipeline showcasing every stage:

```
ingest → chunk → embed (Nomic via Ollama) → store (ChromaDB) → retrieve → answer (Groq)
```

![RAG Explorer pipeline](../../assets/diagrams/02_rag_explorer_pipeline.webp)

| Pipeline dashboard | Search | Chat |
|---|---|---|
| ![Dashboard](../../assets/screenshots/02_rag_dashboard.webp) | ![Search](../../assets/screenshots/03_rag_search.webp) | ![Chat](../../assets/screenshots/04_rag_chat.webp) |

## Why "Explorer"

Most RAG demos hide retrieval behind the chat reply. This one **exposes every stage**: you see the raw chunks, the embeddings model, the retrieved hits with scores, and the grounded answer. That makes it auditable, exactly what DeepEval needs to evaluate retrieval, faithfulness, and grounding metrics.

## Port

`8202`

## Prerequisites

- **Ollama** with `nomic-embed-text` pulled:
  ```bash
  ollama pull nomic-embed-text
  ```
- `GROQ_API_KEY` for live answers (mock mode works without it).

## Environment Setup
1. Copy `.env.sample` to `.env`:
   ```powershell
   copy .env.sample .env
   ```
2. Set `GROQ_API_KEY` (and `RAG_MODEL`, e.g. `qwen/qwen3.8-27b`) in `.env`.
   *(Only `GROQ_API_KEY` is required—OpenAI and Confident AI keys are not used by this app.)*

## Run (Windows / Shared `.venv`)

```powershell
cd 02_rag_explorer
..\..\..\.venv\Scripts\python.exe -m uvicorn app:app --port 8202 --env-file .env
```

Open <http://127.0.0.1:8202>, then visit `/ingest` and click **Reset + Re-seed** to embed the 5 bundled docs into ChromaDB.

> **Compatibility notes:** `app.py` uses Starlette 1.x `templates.TemplateResponse(request, ...)` syntax, and `templates/ingest.html` lists the bundled filenames without exposing the local `data_dir` filesystem path.

## Pages

| Path | What |
|------|------|
| `/` | Pipeline dashboard (stage diagram, store stats) |
| `/ingest` | Seed bundled corpus, upload PDF/MD/TXT, view all chunks |
| `/search` | Pure retrieval: the query goes through embeddings only, view ranked hits |
| `/chat` | Full RAG chat with the retrieval panel exposed below the reply |

## API

| Verb | Path | Body |
|------|------|------|
| GET | `/api/health` | (none) |
| POST | `/api/ingest/seed?reset=true|false` | (none) |
| POST | `/api/ingest/upload` | multipart `file` |
| POST | `/api/ingest/reset` | (none) |
| POST | `/api/search` | `{query, top_k}` |
| POST | `/api/chat` | `{message, top_k, history?}` |
| GET | `/api/chunks?source=…` | (none) |
| GET | `/api/stats` | (none) |

## What is in the bundled corpus

5 e-commerce knowledge files in `data/ecommerce/`:

- `refund_policy.md`
- `shipping_policy.md`
- `return_policy.md`
- `product_catalog.md`
- `faq.md`

These are intentionally rich enough to stress-test retrieval, faithfulness, and hallucination metrics from Subsystem C.
