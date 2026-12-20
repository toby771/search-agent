
import base64
import json
import time
import urllib.request
import urllib.error
import urllib.parse
import os

from pathlib import Path

HERE = Path(__file__).resolve().parent

ENV_PATH = HERE / ".env"

def load_api_key() -> str:
    key = os.environ.get("CURSOR_API_KEY", "").strip()
    if key:
        return key
    if not ENV_PATH.is_file():
        return ""
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        if line.startswith("CURSOR_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""

API_BASE_URL = "https://api.cursor.com/v1"
RUN_POLL_INTERVAL = 2
RUN_TIMEOUT = 600


def cursor_api_request(path: str, api_key: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    credentials = base64.b64encode(f"{api_key}:".encode("utf-8")).decode("ascii")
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
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        print("HTTP Error:", error.code)
        print(error.read().decode("utf-8", errors="replace"))
        raise


def ask_cursor(prompt: str) -> str:
    api_key = load_api_key()

    if not api_key:
        raise ValueError("CURSOR_API_KEY not found in the environment or .env")

    created = cursor_api_request(
        "/agents",
        api_key,
        {"prompt": {"text": prompt}},
    )
    agent_id = urllib.parse.quote(created["agent"]["id"], safe="")
    run_id = urllib.parse.quote(created["run"]["id"], safe="")
    run_path = f"/agents/{agent_id}/runs/{run_id}"
    deadline = time.monotonic() + RUN_TIMEOUT

    while True:
        run = cursor_api_request(run_path, api_key)
        status = run["status"]
        if status == "FINISHED":
            return run["result"]
        if status in {"ERROR", "CANCELLED", "EXPIRED"}:
            raise RuntimeError(f"Cursor Cloud Agent run ended with status {status}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Cursor Cloud Agent did not finish within {RUN_TIMEOUT} seconds")
        time.sleep(RUN_POLL_INTERVAL)


if __name__ == "__main__":
    prompt = "What is an AI agent? Explain with a Python example."

    print("Question:", prompt)

    answer = ask_cursor(prompt)

    print("\nAnswer:")
    print(answer)
