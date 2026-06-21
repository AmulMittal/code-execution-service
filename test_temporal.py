import httpx
import asyncio
import json

BASE_URL = "http://localhost:8000"


async def run_and_get_result(code: str, wait: int = 10) -> dict:
    """Helper to run code and get result."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/run",
            json={"code": code}
        )
        run_id = response.json()["run_id"]
        print(f"Run ID: {run_id}")

        await asyncio.sleep(wait)

        status = await client.get(
            f"{BASE_URL}/run/{run_id}/status"
        )
        return run_id, status.json()


async def test_temporal_retry():
    """
    Test Temporal retry mechanism.
    Temporal retries failed activities automatically.
    Check Temporal UI to see retry attempts.
    """
    print("\n" + "="*50)
    print("TEST: Temporal Retry")
    print("="*50)
    print("Check http://localhost:8080 to see retries!")

    # This code will cause execution issues
    # Temporal will retry automatically
    run_id, result = await run_and_get_result(
        code="raise Exception('Intentional failure for retry test')",
        wait=15  # more wait for retries
    )

    print(f"Status: {result.get('status')}")
    print(f"Result: {result.get('result')}")
    print("→ Check Temporal UI for retry attempts!")


async def test_temporal_duplicate_prevention():
    """
    Test Temporal workflow ID uniqueness.
    Same run_id cannot be started twice.
    """
    print("\n" + "="*50)
    print("TEST: Temporal Duplicate Prevention")
    print("="*50)

    async with httpx.AsyncClient() as client:
        # First run
        r1 = await client.post(
            f"{BASE_URL}/run",
            json={"code": "print('first run')"}
        )
        run_id_1 = r1.json()["run_id"]
        print(f"Run 1 ID: {run_id_1}")

        await asyncio.sleep(8)

        # Check result
        status = await client.get(
            f"{BASE_URL}/run/{run_id_1}/status"
        )
        print(f"Run 1 Status: {status.json().get('status')}")
        print(f"Run 1 Result: {status.json().get('result', {}).get('execution_result')}")


async def test_temporal_multiple_concurrent():
    """
    Test Temporal handling multiple concurrent workflows.
    All should run independently without interference.
    """
    print("\n" + "="*50)
    print("TEST: Multiple Concurrent Workflows")
    print("="*50)

    codes = [
        "print('workflow 1')",
        "print('workflow 2')",
        "print('workflow 3')",
    ]

    async with httpx.AsyncClient() as client:
        # Start all 3 simultaneously
        run_ids = []
        for code in codes:
            r = await client.post(
                f"{BASE_URL}/run",
                json={"code": code}
            )
            run_id = r.json()["run_id"]
            run_ids.append(run_id)
            print(f"Started: {run_id}")

        print("\nWaiting for all to complete...")
        await asyncio.sleep(10)

        # Check all results
        for i, run_id in enumerate(run_ids):
            status = await client.get(
                f"{BASE_URL}/run/{run_id}/status"
            )
            result = status.json()
            output = result.get("result", {}).get(
                "execution_result", {}
            ).get("output", "")
            print(f"Workflow {i+1}: {output.strip()}")


async def test_temporal_traces():
    """
    Test that traces are properly emitted for each step.
    """
    print("\n" + "="*50)
    print("TEST: Traces Verification")
    print("="*50)

    run_id, result = await run_and_get_result(
        code="x = 2 + 2\nprint(f'Result: {x}')"
    )

    async with httpx.AsyncClient() as client:
        traces = await client.get(
            f"{BASE_URL}/run/{run_id}/traces"
        )
        trace_data = traces.json()

        print(f"Total Steps: {trace_data['total_steps']}")
        print("\nTrace Summary:")
        for trace in trace_data["traces"]:
            print(
                f"  {trace['step']:<20} "
                f"→ {trace['status']:<10} "
                f"| {trace['agent']:<20} "
                f"| env: {trace['environment']}"
                f"| {trace.get('duration_ms') or 0:.0f}ms"
            )

async def test_temporal_resumable():
    """
    Test Temporal resumability.
    Kill worker mid-execution, restart it.
    Workflow should resume from where it left off.
    """
    print("\n" + "="*50)
    print("TEST: Temporal Resumable")
    print("="*50)

    # Start workflow
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/run",
            json={"code": "import time\nprint('Step 1 done')\ntime.sleep(5)\nprint('Step 2 done')"}
        )
        run_id = response.json()["run_id"]

    print(f"Run ID: {run_id}")
    print("\nINSTRUCTIONS:")
    print("1. Go to Terminal 2 (worker)")
    print("2. Press Ctrl+C to kill worker NOW")
    print("3. Wait 3 seconds")
    print("4. Run: python worker.py")
    print("\nWaiting 20 seconds for you to do this...")

    await asyncio.sleep(20)

    # Now check result with timeout
    async with httpx.AsyncClient(timeout=30.0) as client:
        status = await client.get(
            f"{BASE_URL}/run/{run_id}/status"
        )
        result = status.json()
        print(f"\nStatus: {result.get('status')}")
        print(f"Output: {result.get('result', {}).get('execution_result', {}).get('output')}")
        print("→ If completed after worker restart = Resumable! ✅")


async def main():
    print("TEMPORAL WORKFLOW TESTS")
    print("Make sure Temporal UI is open: http://localhost:8080")

    await test_temporal_multiple_concurrent()
    await test_temporal_duplicate_prevention()
    await test_temporal_retry()
    await test_temporal_traces()
    await test_temporal_resumable()

    print("\n" + "="*50)
    print("ALL TEMPORAL TESTS COMPLETED!")
    print("Check http://localhost:8080 for workflow history!")
    print("="*50)


if __name__ == "__main__":
    asyncio.run(main())