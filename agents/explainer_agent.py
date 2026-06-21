from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from tracer import trace_agent
import os
from dotenv import load_dotenv

load_dotenv()

llm = ChatGroq(
    api_key=os.getenv("GROQ_API_KEY"),
    model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
)


@trace_agent(
    step="explain_output",
    agent="explainer_agent",
    environment="normal"
)
def explainer_agent(state: dict) -> dict:
    """
    Explainer Agent: Explains execution output
    in simple, user friendly language using Groq LLM.
    """

    code = state["code"]
    execution_result = state.get("execution_result", {})

    # If execution failed
    if not execution_result.get("success"):
        error = execution_result.get("error")
        prompt = f"""You are a helpful Python tutor.

The following Python code failed to execute:
{code}

Error:
{error}

Explain in simple terms:
1. What went wrong
2. How to fix it
"""
    else:
        output = execution_result.get("output")
        prompt = f"""You are a helpful Python tutor.

The following Python code was executed successfully:
{code}

Output:
{output}

Explain in simple terms:
1. What the code did
2. What the output means
"""

    response = llm.invoke([HumanMessage(content=prompt)])

    return {
        **state,
        "explanation": response.content
    }