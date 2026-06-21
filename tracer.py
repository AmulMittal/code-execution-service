import json
import uuid
import time
from datetime import datetime
from pathlib import Path
from functools import wraps

# Traces directory
TRACES_DIR = Path("traces")
TRACES_DIR.mkdir(exist_ok=True)


def emit_trace(
    workflow_id: str,
    step: str,
    status: str,
    agent: str = None,
    environment: str = "normal",
    input_data: dict = None,
    output_data: dict = None,
    error: str = None,
    duration_ms: float = None
):
    """
    Emits a structured trace log for each workflow step.
    Langfuse-style structured tracing.
    """

    trace = {
        "trace_id": str(uuid.uuid4()),
        "workflow_id": workflow_id,
        "step": step,
        "status": status,
        "agent": agent,
        "environment": environment,
        "timestamp": datetime.utcnow().isoformat(),
        "duration_ms": duration_ms,
        "input": input_data,
        "output": output_data,
        "error": error
    }

    # Save to file
    trace_file = TRACES_DIR / f"{workflow_id}.jsonl"
    with open(trace_file, "a") as f:
        f.write(json.dumps(trace) + "\n")

    # Print to console
    print(
        f"[TRACE] {step} → {status}"
        f"{f' | error: {error}' if error else ''}"
    )

    return trace


def trace_agent(step: str, agent: str, environment: str = "normal"):
    """
    Decorator: Automatically emits start, completed,
    and failed traces for any agent function.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(state: dict) -> dict:
            workflow_id = state.get("run_id", "unknown")
            start_time = time.time()

            # Emit start trace
            emit_trace(
                workflow_id=workflow_id,
                step=step,
                status="started",
                agent=agent,
                environment=environment,
                input_data={"code": state.get("code")}
            )

            try:
                # Call actual agent function
                result = func(state)
                duration = (time.time() - start_time) * 1000

                # Emit completed trace
                emit_trace(
                    workflow_id=workflow_id,
                    step=step,
                    status="completed",
                    agent=agent,
                    environment=environment,
                    output_data=result,
                    duration_ms=duration
                )

                return result

            except Exception as e:
                duration = (time.time() - start_time) * 1000

                # Emit failed trace
                emit_trace(
                    workflow_id=workflow_id,
                    step=step,
                    status="failed",
                    agent=agent,
                    environment=environment,
                    error=str(e),
                    duration_ms=duration
                )

                raise

        return wrapper
    return decorator