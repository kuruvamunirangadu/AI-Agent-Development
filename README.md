# Policy Assistant (RAG) — Assignment

This repository implements a Retrieval-Augmented Generation (RAG) policy assistant using FastAPI, FAISS, and Azure/OpenAI for LLM and embeddings.

**Architecture (high level)**
- `DocumentStore` loads text documents from `docs/policies`.
- `EmbeddingBackend` uses Azure OpenAI / OpenAI embeddings.
- `RAGIndex` builds a FAISS index over document chunks.
- `RetrievalAugmentedTool` fetches top chunks for a query.
- `ChatAgent` decides whether to call the tool and calls the LLM with context and session memory.
- `FastAPI` provides `/ask` endpoint in `src/server.py`.

Tech stack
- Python 3.11
- FastAPI + Uvicorn
- FAISS (faiss-cpu)
- Azure OpenAI / OpenAI Python SDK

Quick local run

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate  # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. Set environment variables for either Azure OpenAI or OpenAI API keys. Example (Azure):

```bash
export AZURE_OPENAI_ENDPOINT="https://YOUR_AZURE_OPENAI_ENDPOINT"
export AZURE_OPENAI_API_KEY="YOUR_KEY"
export AZURE_OPENAI_DEPLOYMENT_NAME="YOUR_DEPLOYMENT_NAME"
```

Or with OpenAI:

```bash
export OPENAI_API_KEY="sk-..."
```

3. Run the FastAPI app:

```bash
uvicorn src.server:app --reload --port 8000
```

4. Example request:

```bash
curl -X POST "http://localhost:8000/ask" -H "Content-Type: application/json" \
  -d '{"query":"What is the remote work policy?","session_id":"user123"}'
```

Azure deployment (containerized)

1. Build the Docker image:

```bash
docker build -t policy-assistant:latest .
```

2. Push to Azure Container Registry (ACR) or Docker Hub, then create an Azure Web App for Containers pointing at the image. Alternatively, deploy via Azure App Service using the code deployment option.

Environment variables

- Use App Service application settings or Azure Function configuration to set `AZURE_OPENAI_*` or `OPENAI_API_KEY` securely.

Design decisions
- FAISS local index keeps the architecture simple and free for testing. For production, swap to Azure Cognitive Search or Pinecone.
- The agent uses a simple keyword + heuristic decision to call the retrieval tool.
- Session memory is stored in server memory per `session_id`. For production, persist memory in Redis or a database.

Limitations & future improvements
- FAISS index is in-memory; large document sets require persistent stores.
- Authentication and rate limiting not implemented.
- Add unit tests and CI pipelines.

Files of interest
- `src/server.py` — FastAPI app and `/ask` endpoint
- `src/agent.py` — Agent decision logic, prompt engineering, memory
- `src/rag.py` — FAISS-backed index and chunking
- `src/embeddings.py` — Azure/OpenAI embeddings wrapper
# Policy Agent

An internal policy assistant that consults Azure OpenAI (or OpenAI) and company documents to answer policy questions. It provides both a CLI experience and a FastAPI backend suitable for deployment to Azure App Service.

## Architecture Overview

```
User Query → Agent Router → (optional) Retrieval Tool → LLM → Structured Answer
                             │
                             └── FAISS Index ← Embeddings ← Policy Documents
```

- Agent logic in `src/agent.py` handles prompt construction, heuristic tool routing, and rolling session memory.
- RAG components in `src/rag.py`, `src/embeddings.py`, and `src/tools.py` chunk documents, create embeddings, and perform FAISS similarity search.
- The FastAPI service in `src/server.py` exposes POST `/ask`, manages per-session histories, and returns answers with document sources.
- Azure App Service hosts the FastAPI app with environment variables pointing to Azure OpenAI deployments.

## Tech Stack

- Python 3.11
- FastAPI + Uvicorn
- Azure OpenAI (or OpenAI) responses/embeddings API
- FAISS CPU index
- dotenv for local environment loading

## Setup Instructions

### Local Development

1. Create and activate a Python 3.10+ virtual environment.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables in a `.env` file or your shell:

   ```bash
   # Azure OpenAI (recommended)
   AZURE_OPENAI_ENDPOINT=https://YOUR-RESOURCE.openai.azure.com/
   AZURE_OPENAI_API_KEY=YOUR_AZURE_KEY
   AZURE_OPENAI_DEPLOYMENT_NAME=YOUR_DEPLOYMENT
   AZURE_OPENAI_API_VERSION=2024-02-15-preview
   AZURE_OPENAI_EMBEDDING_DEPLOYMENT=YOUR_EMBEDDING_DEPLOYMENT

   # Optional: fallback to OpenAI
   OPENAI_API_KEY=YOUR_OPENAI_KEY
   OPENAI_MODEL=gpt-4o-mini
   OPENAI_EMBEDDING_MODEL=text-embedding-3-small
   ```

4. Run the CLI agent:

   ```bash
   python -m src.main
   ```

Type your question at the prompt. Enter `exit` to stop the session.

### REST API Mode

Start the FastAPI server:

```bash
uvicorn src.server:app --reload
```

Send a request:

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the escalation steps?", "session_id": "team-123"}'
```

Response shape:

```json
{
  "answer": "...",
  "source": ["support_playbook"]
}
```

### Azure Deployment

Follow the provision-and-deploy guide in [azure/appservice_deploy.md](azure/appservice_deploy.md#L1-L204). It covers resource group creation, Azure OpenAI configuration, App Service setup, environment variables, ZIP deployment, optional Dockerization, and Azure Monitor integration.

## Included Sample Knowledge Base

- Remote Work Policy
- Time Off Policy
- Product FAQ
- Security Guidelines
- Support Escalation Playbook

## How It Works

1. The agent inspects each query using keyword heuristics to decide whether to run the retrieval tool.
2. Documents under `docs/policies` are chunked and embedded, then indexed with FAISS.
3. When retrieval triggers, the top chunks (with metadata) are passed to the LLM as structured JSON.
4. The agent calls the configured LLM with the system prompt, conversation history, tool results, and user message.
5. Responses are stored in a bounded memory buffer (three turns) to support follow-up questions.

## Design Decisions

- **Heuristic tool routing:** Keeps latency and cost low while still invoking retrieval on policy-centric queries.
- **Session-based memory:** Retains recent turns to support follow-up questions without overloading the prompt.
- **FAISS IndexFlatIP:** Uses normalized vectors for cosine similarity without requiring additional infrastructure.
- **Structured tool payloads:** JSON blocks give the LLM explicit context and source names for citation.
- **Stateless scaling:** Per-session histories live in-memory dictionaries, allowing horizontal scaling with external caching if needed.

## Limitations & Future Improvements

- **Ephemeral session storage:** Histories reset when the process restarts; persistent storage (Redis, Cosmos DB) would improve resilience.
- **Simple routing heuristics:** Upgrade to LLM classification or confidence scoring to avoid unnecessary retrievals.
- **Document refresh:** Re-embedding currently requires manual rebuild; add background tasks or CI triggers for updates.
- **Observability:** Integrate structured logging, tracing, and dashboards via Azure Monitor or OpenTelemetry.
- **Security:** Add authentication (Azure AD, API keys) before exposing the API publicly.

## Extending

- Add more policy files under `docs/policies` (plain text) and rebuild the index.
- Adjust heuristic routing by editing `_should_use_tool` in `src/agent.py`.
- Tweak the memory window or prompt behavior through constructor parameters in `src/main.py`.
