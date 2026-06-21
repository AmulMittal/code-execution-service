from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from tracer import trace_agent
import os
import json
from dotenv import load_dotenv

load_dotenv()

llm = ChatGroq(
    api_key=os.getenv("GROQ_API_KEY"),
    model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
)

SANDBOX_AVAILABLE_LIBRARIES = [
    "math", "random", "datetime", "json",
    "re", "collections", "itertools",
    "functools", "string", "time",
    "numpy", "pandas"
]


@trace_agent(
    step="dependency_check",
    agent="dependency_agent",
    environment="normal"
)
def dependency_agent(state: dict) -> dict:
    """
    Dependency Agent: Checks if required libraries
    are available in sandbox environment.
    """
    prompt = f"""You are a Python dependency analyzer.

Analyze this Python code and extract all imported libraries.

Code:
{state["code"]}

Available libraries in sandbox:
{SANDBOX_AVAILABLE_LIBRARIES}

STRICT INSTRUCTIONS:
- Respond with ONLY a JSON object
- No explanation, no text before or after
- No markdown, no code blocks
- Just raw JSON

Required format:
{{"imports": ["lib1", "lib2"], "missing": ["lib3"], "ready": true}}"""

    response = llm.invoke([HumanMessage(content=prompt)])
    print(f"[DEBUG] Dependency raw response: {response.content}")
    result = json.loads(response.content)
    print(f"[DEBUG] Dependency parsed result: {result}")

    return {
       
        "dependency_check": result,
        "dependency_passed": bool(result.get("ready", False))
    }