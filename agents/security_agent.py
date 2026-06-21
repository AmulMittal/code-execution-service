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


@trace_agent(
    step="security_check",
    agent="security_agent",
    environment="normal"
)
def security_agent(state: dict) -> dict:
    """
    Security Agent: Analyzes code for dangerous patterns.
    """
    prompt = f"""You are a strict security scanner for Python code.

AUTOMATICALLY mark as UNSAFE if you see ANY of these:
- os.system, os.popen, os.exec
- subprocess.run, subprocess.call, subprocess.Popen
- requests.get, requests.post, urllib
- socket, http.client
- eval(), exec()
- open() for writing

Code:
{state["code"]}

STRICT INSTRUCTIONS:
- Respond with ONLY a JSON object
- Just raw JSON, nothing else

Format:
{{"safe": true or false, "reason": "reason"}}"""

    response = llm.invoke([HumanMessage(content=prompt)])

    print(f"[DEBUG] Security raw response: {response.content}")
    

    result = json.loads(response.content)

    print(f"[DEBUG] Security parsed result: {result}")


    final_return = {
        "security_check": result,
        "security_passed": bool(result["safe"])
    }
    print(f"[DEBUG] SECURITY RETURNING security_passed: {final_return['security_passed']}")
    print(f"[DEBUG] SECURITY RETURNING TYPE: {type(final_return['security_passed'])}")
    return final_return