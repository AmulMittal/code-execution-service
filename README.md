# Code Execution Service

A production-grade multi-agent AI system that executes 
Python code safely using isolated sandboxes, durable 
Temporal workflows, and structured observability.

## Architecture

```
User Request
     ↓
FastAPI API
     ↓
Temporal Workflow (durable + retryable)
     ↓
LangGraph Multi-Agent Graph
     ↓
Security Agent ──┐ (parallel)
Dependency Agent─┘
     ↓
Executor Agent (Docker Sandbox)
     ↓
Explainer Agent (Groq LLM)
     ↓
Structured Response + Traces
```

## Agents

- **Security Agent** — Analyzes code for dangerous patterns using Groq LLM
- **Dependency Agent** — Checks if required libraries are available in sandbox
- **Executor Agent** — Runs code in isolated Docker sandbox
- **Explainer Agent** — Explains output in simple language using Groq LLM

## Isolation Model

Untrusted code runs inside a Docker container with strict restrictions:

```bash
docker run \
  --network=none \      # No internet access
  --memory=256m \       # Memory limit
  --cpus=0.5 \         # CPU limit
  --cap-drop=ALL \      # No system capabilities
  sandbox-python        # Custom image with pre-installed libs
```

**Why Docker sandbox?**
- No host network access — cannot make external calls
- Memory and CPU limits — prevents resource exhaustion
- All capabilities dropped — no system-level operations
- Read-only code mount — cannot modify host filesystem

**Production note:**
Locally we use Docker sandbox with strict restrictions.
In production, Firecracker microVM or gVisor would be used
for stronger kernel-level isolation.

## Retry/Timeout Strategy

Temporal handles all retry and resumability automatically:

```python
RetryPolicy(
    maximum_attempts=3,
    initial_interval=timedelta(seconds=1),
    maximum_interval=timedelta(seconds=10),
    backoff_coefficient=2.0
)
```

- **Durable** — Workflow state persisted after every step
- **Retryable** — Auto retry with exponential backoff on failure
- **Resumable** — Crash recovery resumes from last completed step
- **Timeout** — Each activity has 120 second max execution time

## Multi-tenant Hardening

For production multi-tenant deployment:

1. **Per-run isolation** — Each execution gets its own Docker container
2. **Resource limits** — Memory and CPU capped per container
3. **Network isolation** — `--network=none` prevents cross-tenant calls
4. **Trace isolation** — Each run has unique `run_id` — traces separated
5. **No shared state** — Containers removed after execution (`remove=True`)
6. **Rate limiting** — Add per-user rate limits on `/run` endpoint
7. **Auth** — Add JWT/OAuth2 on all endpoints

## API

```
POST /run                    Start a workflow
GET  /run/{run_id}/status    Get result
GET  /run/{run_id}/stream    Stream real-time updates (SSE)
GET  /run/{run_id}/traces    Get structured traces
```

## Traces (Langfuse-style)

Every workflow step emits structured traces:

```json
{
  "trace_id": "uuid",
  "workflow_id": "run-id",
  "step": "security_check",
  "status": "completed",
  "agent": "security_agent",
  "environment": "normal",
  "timestamp": "2026-06-21T10:00:00",
  "duration_ms": 346,
  "input": {"code": "print('hello')"},
  "output": {"safe": true}
}
```

## Setup

```bash
# 1. Start Temporal
docker-compose up -d

# 2. Install dependencies
pip install -r requirements.txt

# 3. Build sandbox image
docker build -f Dockerfile.sandbox -t sandbox-python .

# 4. Set environment variables
cp .env.example .env
# Add GROQ_API_KEY

# 5. Start FastAPI
uvicorn main:app --reload

# 6. Start Worker
python worker.py
```

## Tech Stack

- **LangGraph** — Multi-agent orchestration
- **Temporal** — Durable workflow engine
- **Docker** — Sandbox isolation
- **Groq** — LLM inference (llama-3.3-70b-versatile)
- **FastAPI** — API server
- **SSE** — Real-time streaming