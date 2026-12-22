
import os
import hmac
import socket
import ipaddress
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
from dotenv import load_dotenv
from pydantic import AnyHttpUrl

from mcp.server import MCPServer
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings


# --------------------------------------------------
# 1. Environment configuration
# --------------------------------------------------

load_dotenv()

MCP_AUTH_TOKEN = os.getenv("MCP_AUTH_TOKEN")
MCP_PUBLIC_URL = os.getenv("MCP_PUBLIC_URL", "").rstrip("/")

if not MCP_AUTH_TOKEN or not MCP_PUBLIC_URL:
    raise ValueError("MCP_AUTH_TOKEN and MCP_PUBLIC_URL are required")

RESOURCE_URL = f"{MCP_PUBLIC_URL}/mcp"


# --------------------------------------------------
# 2. Bearer token authentication
# --------------------------------------------------

class StaticTokenVerifier(TokenVerifier):

    async def verify_token(self, token: str) -> AccessToken | None:

        if hmac.compare_digest(token, MCP_AUTH_TOKEN):
            return AccessToken(
                token=token,
                client_id="cursor-cloud-agent",
                scopes=["web:research"],
                resource=RESOURCE_URL,
            )

        return None


mcp = MCPServer(
    "Web Research",
    token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("https://auth.example.com"),
        resource_server_url=AnyHttpUrl(RESOURCE_URL),
        required_scopes=["web:research"],
        validate_token_resource=True,
    ),
)


# --------------------------------------------------
# 3. Tool: Search the web
# --------------------------------------------------

@mcp.tool()
def web_search(query: str, max_results: int = 5) -> list[dict]:
    """
    Search the web for information about a topic.

    Returns titles, URLs, and snippets for relevant webpages.
    """

    if not query.strip():
        raise ValueError("Search query cannot be empty")

    max_results = max(1, min(max_results, 10))

    results = DDGS().text(
        query,
        max_results=max_results,
    )

    return [
        {
            "title": item.get("title", ""),
            "url": item.get("href", ""),
            "snippet": item.get("body", ""),
        }
        for item in results
    ]


# --------------------------------------------------
# 4. Tool: Search recent news
# --------------------------------------------------

@mcp.tool()
def search_news(
    query: str,
    max_results: int = 5,
    timelimit: str = "w",
) -> list[dict]:
    """
    Search news articles about a topic.

    timelimit:
        d = past day
        w = past week
        m = past month
    """

    if not query.strip():
        raise ValueError("News query cannot be empty")

    if timelimit not in {"d", "w", "m"}:
        raise ValueError("timelimit must be d, w or m")

    max_results = max(1, min(max_results, 10))

    results = DDGS().news(
        query=query,
        timelimit=timelimit,
        max_results=max_results,
    )

    return [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("body", ""),
            "date": item.get("date", ""),
            "source": item.get("source", ""),
        }
        for item in results
    ]


# --------------------------------------------------
# 5. URL safety checks for webpage fetching
# --------------------------------------------------


def validate_public_url(url: str) -> None:
    """
    Only allow public HTTP/HTTPS URLs.
    Reject localhost and private/internal IP addresses.
    """

    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are allowed")

    if not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Invalid URL")

    hostname = parsed.hostname

    try:
        addresses = [
            item[4][0]
            for item in socket.getaddrinfo(
                hostname,
                None,
                type=socket.SOCK_STREAM,
            )
        ]
    except socket.gaierror:
        raise ValueError("Could not resolve hostname")

    if not addresses:
        raise ValueError("Hostname did not resolve")

    for address in addresses:
        ip = ipaddress.ip_address(address)

        if not ip.is_global:
            raise ValueError("Private or reserved network addresses are blocked")


# --------------------------------------------------
# 6. Tool: Fetch and extract a webpage
# --------------------------------------------------

@mcp.tool()
def fetch_page(url: str) -> dict:
    """
    Fetch a public webpage and extract its readable text.

    Returns the page title, final URL, and extracted text.
    """

    validate_public_url(url)

    response =  requests.get(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; WebResearchAgent/1.0)"
        },
        timeout=15,
        allow_redirects=False,
        stream=True,
    )

    try:
        # Do not follow redirects automatically.
        if 300 <= response.status_code < 400:
            raise ValueError(
                "The webpage redirected. Search for its description URL "
                "and fetch that URL separately."
            )

        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").lower()

        if not (
            "text/html" in content_type
            or "text/plain" in content_type
        ):
            raise ValueError("Only HTML and plain-text pages are supported")

        # Limit the download response to approximately 1MB.
        chunks = []
        total_size = 0
        max_size = 1_000_000

        for chunk in response.iter_content(chunk_size=8192):
            total_size += len(chunk)

            if total_size > max_size:
                raise ValueError("Webpage is too large to fetch")

            chunks.append(chunk)

        html = b"".join(chunks).decode(
            response.encoding or "utf-8",
            errors="replace",
        )

        soup = BeautifulSoup(html, "html.parser")

        # Remove non-content elements.
        for element in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "noscript",
        ]):
            element.decompse()

        title = soup.title.get_text(strip=True) if soup.title else ""

        text = soup.get_text(
            separator="\n",
            strip=True,
        )

        return {
            "title": title,
            "url": url,
            "content": text[:12000],
        }

    finally:
        response.close()

# --------------------------------------------------
# 7. Start MCP server
# --------------------------------------------------

if __name__ == "__main__":

    print("Starting Web Research MCP Server...")
    print(f"Public URL: {MCP_PUBLIC_URL}")

    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8000,
        stateless_http=True,
        json_response=True,
    )
