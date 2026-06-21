from sandbox import run_in_sandbox
from tracer import trace_agent


@trace_agent(
    step="code_execution",
    agent="executor_agent",
    environment="sandbox"
)
def executor_agent(state: dict) -> dict:
    """
    Executor Agent: Runs code in isolated Docker sandbox.
    Only executes if security and dependency checks passed.
    """

    # Check if security failed
    if not state.get("security_passed"):
        return {
            **state,
            "execution_result": {
                "success": False,
                "output": None,
                "error": "Security check failed. Code is unsafe."
            }
        }

    # Check if dependency failed
    if not state.get("dependency_passed"):
        missing = state.get(
            "dependency_check", {}
        ).get("missing", [])

        return {
            **state,
            "execution_result": {
                "success": False,
                "output": None,
                "error": f"Missing libraries: {missing}"
            }
        }

    # Both checks passed — run in sandbox
    result = run_in_sandbox(state["code"])

    return {
        **state,
        "execution_result": result
    }