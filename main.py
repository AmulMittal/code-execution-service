import json
from pathlib import Path
import uuid
import asyncio
import os
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from temporalio.client import Client
from workflow import CodeExecutionWorkflow, CodeExecutionInput
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# In-memory store for run status
runs = {}

# Temporal client (initialized on startup)
temporal_client = None


@app.on_event("startup")
async def startup():
    """Connect to Temporal server on startup."""
    global temporal_client
    temporal_client = await Client.connect(
        os.getenv("TEMPORAL_HOST", "localhost:7233")
    )


class RunRequest(BaseModel):
    code: str


@app.post("/run")
async def start_run(request: RunRequest):
    """Start a new code execution workflow."""

    run_id = str(uuid.uuid4())

    # Store initial status
    runs[run_id] = {
        "status": "started",
        "code": request.code,
        "result": None
    }

    # Start Temporal workflow
    await temporal_client.start_workflow(
        CodeExecutionWorkflow.run,
        CodeExecutionInput(
            code=request.code,
            run_id=run_id
        ),
        id=run_id,
        task_queue="code-execution-queue"
    )

    return {
        "run_id": run_id,
        "status": "started"
    }


@app.get("/run/{run_id}/status")
async def get_status(run_id: str):
    """Get current status of a workflow run."""

    if run_id not in runs:
        return {"error": "Run not found"}

    # Get status from Temporal
    handle = temporal_client.get_workflow_handle(run_id)

    try:
        result = await handle.result()
        runs[run_id]["status"] = "completed"
        runs[run_id]["result"] = result
    except Exception as e:
        runs[run_id]["status"] = "running"

    return runs[run_id]


@app.get("/run/{run_id}/stream")
async def stream_status(run_id: str):
    """Stream real-time status updates using SSE."""

    async def event_generator():
        if run_id not in runs:
            yield f"data: {json.dumps({'error': 'Run not found'})}\n\n"
            return

        # Already completed?
        if runs[run_id]["status"] == "completed":
            yield f"data: {json.dumps({'status': 'completed', 'result': runs[run_id]['result']})}\n\n"
            return

        handle = temporal_client.get_workflow_handle(run_id)
        max_attempts = 30  # 30 seconds max wait

        for _ in range(max_attempts):
            try:
                result = await handle.result()

                runs[run_id]["status"] = "completed"
                runs[run_id]["result"] = result

                yield f"data: {json.dumps({'status': 'completed', 'result': result})}\n\n"
                return

            except Exception:
                yield f"data: {json.dumps({'status': 'running'})}\n\n"
                await asyncio.sleep(1)

        yield f"data: {json.dumps({'status': 'timeout'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )





@app.get("/run/{run_id}/traces")
async def get_traces(run_id: str):
    """Get structured traces for a workflow run."""
    
    trace_file = Path(f"traces/{run_id}.jsonl")
    
    if not trace_file.exists():
        return {"error": "Traces not found"}
    
    traces = []
    with open(trace_file, "r") as f:
        for line in f:
            traces.append(json.loads(line))
    
    return {
        "run_id": run_id,
        "total_steps": len(traces),
        "traces": traces
    }