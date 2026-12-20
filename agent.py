import base64
import json
import time
import urllib.request
import urllib.error
import urllib.parse
import os

from pathlib import Path
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
ENV_PATH = HERE / ".env"

load_dotenv(ENV_PATH)

API_BASE_URL = "https://api.cursor.com/v1"

RUN_POLL_INTERVAL = 2
RUN_TIMEOUT = 600

# Environment variables
MCP_AUTH_TOKEN = os.getenv("MCP_AUTH_TOKEN")
MCP_PUBLIC_URL = os.getenv("MCP_PUBLIC_URL", "").rstrip("/")

CALCULATOR_MCP_URL = f"{MCP_PUBLIC_URL}/mcp"

def load_api_key() -> str:
    key = os.getenv("CURSOR_API_KEY", "").strip()

    if key:
        return key

    return key

def cursor_api_request(
    path: str,
    api_key: str,
    payload: dict | None = None
) -> dict:

    data = (
        json.dumps(payload).encode("utf-8")
        if payload is not None
        else None
    )

    credentials = base64.b64encode(
        f"{api_key}:".encode("utf-8")
    ).decode("ascii")

    request = urllib.request.Request(
        f"{API_BASE_URL}{path}",
        data=data,
        headers={
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json",
        },
        method="POST" if payload is not None else "GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:

            return json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        print("HTTP_Error: ", error.code)
        print(error.read().decode("utf-8", errors="replace"))

        raise

def ask_cursor(prompt: str) -> str:

    api_key = load_api_key()

    if not api_key:
        raise ValueError("CURSOR_API_KEY not found")

    if not MCP_AUTH_TOKEN:
        raise ValueError("MCP_AUTH_TOKEN not found")

    if not MCP_PUBLIC_URL:
        raise ValueError("MCP_PUBLIC_URL not found")

    # Config MCP Servers for Cursor
    mcp_servers = [
        {
            "name": "calculator",
            "type": "http",
            "url": CALCULATOR_MCP_URL,
            "headers": {
                "Authorization": f"Bearer {MCP_AUTH_TOKEN}"
            }            
        }
    ]

    # Create Cursor Cloud Agent
    created = cursor_api_request(
        "/agents",
        api_key,
        {
            "prompt": {
                "text": prompt,
            },
            "mcpServers": mcp_servers,
        }
    )

    agent_id = urllib.parse.quote(
        created["agent"]["id"],
        safe=""
    )

    run_id = urllib.parse.quote(
        created["run"]["id"],
        safe=""
    )

    run_path = f"/agents/{agent_id}/runs/{run_id}"

    deadline = time.monotonic() + RUN_TIMEOUT

    # Poll agent execution
    while True:
        run = cursor_api_request(
            run_path,
            api_key
        )

        status = run["status"]

        print(f"Agent status: {status}")

        if status == "FINISHED":
            return run["result"]

        if status in {"ERROR", "CANCELLED", "EXPIRED"}:
            raise RuntimeError(
                f"Cursor Agent ended with status {status}"
            )

        if time.monotonic() >= deadline:
            raise TimeoutError(
                "Cursor Cloud Agent timed out"
            )

        time.sleep(RUN_POLL_INTERVAL)

if __name__ == "__main__":
    prompt = """
    You have access to a calculator MCP server.

    Use its multiply tool to calculate:

    125 * 8

    Do not calculate mentally.

    Explain:
    1. Which MCP tool you called.
    2. The arguments you provided.
    3. The result returned by the tool.
    """

    print("Question:", prompt)

    answer = ask_cursor(prompt)

    print("\nAnswer:")
    print(answer)
