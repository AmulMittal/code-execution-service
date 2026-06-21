import docker
import tempfile
import os


def run_in_sandbox(code: str) -> dict:
    """
    Executes Python code in isolated Docker sandbox.
    No network access, limited memory and CPU.
    """

    client = docker.from_env()

    # Write code to temp file
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".py",
        delete=False
    ) as f:
        f.write(code)
        temp_file = f.name

    try:
        # Run in isolated Docker container
        output = client.containers.run(
            image="sandbox-python", 

            # Execute the code file
            command=f"python /sandbox/code.py",

            # Isolation settings
            network_mode="none",        # no internet
            mem_limit="256m",           # memory limit
            nano_cpus=500000000,        # 0.5 CPU
            read_only=False,
            cap_drop=["ALL"],           # drop all capabilities

            # Mount temp file
            volumes={
                temp_file: {
                    "bind": "/sandbox/code.py",
                    "mode": "ro"        # read only
                }
            },

            # Auto remove container after run
            remove=True,
        )

        return {
            "success": True,
            "output": output.decode("utf-8"),
            "error": None
        }

    except docker.errors.ContainerError as e:
        return {
            "success": False,
            "output": None,
            "error": str(e.stderr.decode("utf-8"))
        }

    except Exception as e:
        return {
            "success": False,
            "output": None,
            "error": str(e)
        }

    finally:
        # Clean up temp file
        os.unlink(temp_file)