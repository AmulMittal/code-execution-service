import httpx
import asyncio
import json


BASE_URL = "http://localhost:8000"


async def run_test(name: str, code: str):
    """Run a single test case and print result."""
    
    print(f"\n{'='*50}")
    print(f"TEST: {name}")
    print(f"CODE: {code}")
    print('='*50)
    
    async with httpx.AsyncClient() as client:
        # Start run
        response = await client.post(
            f"{BASE_URL}/run",
            json={"code": code}
        )
        run_id = response.json()["run_id"]
        print(f"Run ID: {run_id}")
        
        # Wait for result
        await asyncio.sleep(5)
        
        # Get status
        status = await client.get(
            f"{BASE_URL}/run/{run_id}/status"
        )
        result = status.json()
        
        print(f"Security Passed: {result['result']['security_passed']}")
        print(f"Dependency Passed: {result['result']['dependency_passed']}")
        print(f"Execution Success: {result['result']['execution_result'].get('success')}")
        print(f"Output: {result['result']['execution_result'].get('output')}")
        print(f"Error: {result['result']['execution_result'].get('error')}")
        
        # Get traces
        traces = await client.get(
            f"{BASE_URL}/run/{run_id}/traces"
        )
        print(f"Total Trace Steps: {traces.json()['total_steps']}")
        
        return result


async def main():
    
    # Test 1 — Simple print (PASS)
    await run_test(
        name="Simple Print — Should PASS",
        code='print("hello world")'
    )
    
    # Test 2 — Math calculation (PASS)
    await run_test(
        name="Math Calculation — Should PASS",
        code="""
result = sum([i**2 for i in range(10)])
print(f"Sum of squares: {result}")
"""
    )
    
    # Test 3 — Dangerous code (FAIL — security)
    await run_test(
        name="Dangerous Code — Should FAIL security",
        code="""
import os
os.system("rm -rf /")
"""
    )
    
    # Test 4 — Missing library (FAIL — dependency)
    await run_test(
        name="Missing Library — Should FAIL dependency",
        code="""
import tensorflow as tf
model = tf.keras.Model()
"""
    )
    
    # Test 5 — Network access (FAIL — security)
    await run_test(
        name="Network Access — Should FAIL security",
        code="""
import requests
response = requests.get("http://evil.com")
print(response.text)
"""
    )
    
    # Test 6 — Available library (PASS)
    await run_test(
        name="Pandas Available — Should PASS",
        code="""
import pandas as pd
df = pd.DataFrame({"a": [1,2,3], "b": [4,5,6]})
print(df)
"""
    )
    
    # Test 7 — Syntax error (FAIL — execution)
    await run_test(
        name="Syntax Error — Should FAIL execution",
        code="""
def broken_function(
    print("missing closing bracket"
"""
    )

    print(f"\n{'='*50}")
    print("ALL TESTS COMPLETED!")
    print('='*50)


if __name__ == "__main__":
    asyncio.run(main())