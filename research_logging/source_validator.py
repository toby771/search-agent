
import hashlib
import re
from urllib.parse import urlsplit, urlunsplit


MIN_CONTENT_LENGTH = 200

BLOCKED_PAGE_MARKERS = [
    "access denied",
    "verify you are human",
    "enable javascript",
    "captcha",
    "robot check",
    "page not found",
]


def normalize_url(url: str) -> str:
    """Normalize a URL for consistent source identification."""

    parsed = urlsplit(url.strip())

    scheme = parsed.scheme.lower()
    hostname = (parsed.hostname or "").lower()

    if not scheme or not hostname:
        raise ValueError("Invalid source URL")

    # Remove default ports.
    port = parsed.port
    if port and not (
        (scheme == "https" and port == 443)
        or (scheme == "http" and port == 80)
    ):
        hostname = f"{hostname}:{port}"

    path = parsed.path or "/"

    # Remove URL fragments. They do not identify a different webpage.
    return urlunsplit((
        scheme,
        hostname,
        path,
        parsed.query,
        "",
    ))


def validate_source(
    title: str,
    url: str,
    content: str,
) -> dict:
    """
    Check whether extracted webpage content is usable
    before storing it in the RAG database.
    """

    title = " ".join((title or "").split())
    content = (content or "").strip()

    normalized_url = normalize_url(url)

    # Normalize whitespace for consistent hashing.
    normalized_content = re.sub(r"\s+", " ", content).strip()

    content_length = len(normalized_content)

    content_hash = hashlib.sha256(
        normalized_content.encode("utf-8")
    ).hexdigest()

    errors = []
    warnings = []

    if not title:
        errors.append("Missing page title")

    if content_length < MIN_CONTENT_LENGTH:
        errors.append(
            f"Content too short: {content_length} characters"
        )

    lowered_content = normalized_content.lower()
    lowered_title = title.lower()

    for marker in BLOCKED_PAGE_MARKERS:
        if marker in lowered_title or (
            content_length < 1000 and marker in lowered_content
        ):
            errors.append(
                f"Page may be blocked or unusable: {marker}"
            )
            break

    if content_length < 500:
        warnings.append("Short page; review before relying on it")

    return {
        "valid": len(errors) == 0,
        "title": title,
        "url": normalized_url,
        "content_length": content_length,
        "content_hash": content_hash,
        "errors": errors,
        "warnings": warnings,
    }
