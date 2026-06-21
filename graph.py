from langgraph.graph import StateGraph, END
from langgraph.types import Send
from typing import TypedDict, Annotated
from agents.security_agent import security_agent
from agents.dependency_agent import dependency_agent
from agents.executor_agent import executor_agent
from agents.explainer_agent import explainer_agent


class AgentState(TypedDict):
    code: Annotated[str, lambda a, b: b if b else a]
    run_id: Annotated[str, lambda a, b: b if b else a]
    security_check: Annotated[dict, lambda a, b: b if b else a]
    security_passed: Annotated[bool, lambda a, b: b]  # ← simple last value
    dependency_check: Annotated[dict, lambda a, b: b if b else a]
    dependency_passed: Annotated[bool, lambda a, b: b]  # ← simple last value
    execution_result: Annotated[dict, lambda a, b: b if b else a]
    explanation: Annotated[str, lambda a, b: b if b else a]


def parallel_checks(state: AgentState):
    """
    Fan-out: sends state to both agents in parallel.
    """
    return [
        Send("security_agent", state),
        Send("dependency_agent", state)
    ]


def sync_node(state: AgentState) -> AgentState:
    print(f"[DEBUG] ALL STATE KEYS: {list(state.keys())}")
    print(f"[DEBUG] security_passed VALUE: {state.get('security_passed')}")
    print(f"[DEBUG] security_passed TYPE: {type(state.get('security_passed'))}")
    return state

def should_execute(state: AgentState) -> str:
    """
    Routes to executor if both checks passed.
    """
    security = state.get("security_passed", False)
    dependency = state.get("dependency_passed", False)
    print(f"[DEBUG] should_execute: security={security}, dependency={dependency}")
    if security and dependency:
        return "execute"
    return "skip"


def build_graph():
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("security_agent", security_agent)
    graph.add_node("dependency_agent", dependency_agent)
    graph.add_node("sync_node", sync_node)
    graph.add_node("executor_agent", executor_agent)
    graph.add_node("explainer_agent", explainer_agent)

    # START → parallel fan-out
    graph.add_conditional_edges(
        "__start__",
        parallel_checks,
        ["security_agent", "dependency_agent"]
    )

    # Both agents → sync node
    graph.add_edge("security_agent", "sync_node")
    graph.add_edge("dependency_agent", "sync_node")

    # Sync node → conditional check
    graph.add_conditional_edges(
        "sync_node",
        should_execute,
        {
            "execute": "executor_agent",
            "skip": "explainer_agent"
        }
    )

    # Executor → Explainer → END
    graph.add_edge("executor_agent", "explainer_agent")
    graph.add_edge("explainer_agent", END)

    return graph.compile()


agent_graph = build_graph()