import asyncio
import os
from temporalio.client import Client
from temporalio.worker import Worker
from workflow import CodeExecutionWorkflow, run_agent_graph
from dotenv import load_dotenv

load_dotenv()


async def main():
    """
    Temporal worker: Listens to task queue and
    executes workflows and activities.
    """

    # Connect to Temporal server
    client = await Client.connect(
        os.getenv("TEMPORAL_HOST", "localhost:7233")
    )

    # Start worker
    worker = Worker(
        client,
        task_queue="code-execution-queue",
        workflows=[CodeExecutionWorkflow],
        activities=[run_agent_graph]
    )

    print("Worker started — listening on code-execution-queue")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())