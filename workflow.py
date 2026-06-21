from temporalio import workflow, activity
from temporalio.common import RetryPolicy
from datetime import timedelta
from dataclasses import dataclass


@dataclass
class CodeExecutionInput:
    code: str
    run_id: str


@activity.defn
async def run_agent_graph(input: CodeExecutionInput) -> dict:
    """
    Activity: Runs LangGraph multi-agent graph.
    Wrapped in Temporal for durability and retry.
    """
    # Import here to avoid circular imports
    from graph import agent_graph

    result = await agent_graph.ainvoke({
        "code": input.code,
        "run_id": input.run_id,
        "security_check": {},
        "security_passed": True,
        "dependency_check": {},
        "dependency_passed": True,
        "execution_result": {},
        "explanation": ""
    })

    return {
        "run_id": input.run_id,
        "security_passed": result.get("security_passed"),
        "dependency_passed": result.get("dependency_passed"),
        "execution_result": result.get("execution_result"),
        "explanation": result.get("explanation")
    }


@workflow.defn
class CodeExecutionWorkflow:
    @workflow.run
    async def run(self, input: CodeExecutionInput) -> dict:
        """
        Temporal workflow: Durable, retryable code execution.
        """
        result = await workflow.execute_activity(
            run_agent_graph,
            input,
            start_to_close_timeout=timedelta(seconds=120),
            retry_policy=RetryPolicy(
                maximum_attempts=3,
                initial_interval=timedelta(seconds=1),
                maximum_interval=timedelta(seconds=10),
                backoff_coefficient=2.0
            )
        )

        return result