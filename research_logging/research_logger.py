
import json
import logging
from datetime import datetime, timezone
from pathlib import Path


LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("research_agent")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    handler = logging.FileHandler(
        LOG_DIR / "research.log",
        encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)


def log_tool_call(
    tool_name: str,
    status: str,
    details: dict | None = None
):
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tool": tool_name,
        "status": status,
        "details": details or {}
    }

    logger.info(json.dumps(event, ensure_ascii=False, default=str))


def log_error(
    tool_name: str,
    error: Exception,
    details: dict | None = None
):
    event_details = details or {}
    event_details["error"] = str(error)

    log_tool_call(
        tool_name=tool_name,
        status="ERROR",
        details=event_details
    )
