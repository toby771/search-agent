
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
from mcp.server.transport_security import TransportSecuritySettings

from rag.pipeline import RAGPipeline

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
# 2. RAG initialization
# --------------------------------------------------

_rag = None


def get_rag() -> RAGPipeline:
    """
    Initialize RAGPipeline only when a RAG tool is called.
    Reuse the same instance afterward.
    """

    global _rag

    if _rag is None:
        print("Initializing RAG pipeline...")
        _rag = RAGPipeline()
        print("RAG pipeline ready.")

    return _rag


# --------------------------------------------------
# 3. Bearer token authentication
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
# 4. Tool: Search the web
# --------------------------------------------------

@mcp.tool()
def web_search(query: str, max_results: int = 5) -> list[dict]:
    """
    Search the web and return titles, URLs, and snippets.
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
# 5. Tool: Search recent news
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
# 6. URL safety checks for webpage fetching
# --------------------------------------------------

def validate_public_url(url: str) -> None:

    """Only allow public HTTP/HTTPS URLs."""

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
# 7. Tool: Fetch and extract a webpage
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
            element.decompose()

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
# 8. RAG Tool: Retrieve existing knowledge
# --------------------------------------------------

@mcp.tool()
async def rag_retrieve(
    query: str,
    top_k: int = 5,
    document_type: str | None = None,
    url: str | None = None,
    title: str | None = None,
    candidate_k: int = 20,
    max_distance: float | None = 0.8,
) -> dict:
    """Retrieve and rerank relevant knowledge from the RAG database."""

    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty")

    top_k = max(1, min(top_k, 10))
    candidate_k = max(top_k, min(candidate_k, 50))

    results = get_rag().retrieve(
        query=query,
        top_k=top_k,
        document_type=document_type,
        url=url,
        title=title,
        candidate_k=candidate_k,
        max_distance=max_distance,
    )

    return {
        "query": query,
        "filters": {
            "document_type": document_type,
            "url": url,
            "title": title,
        },
        "candidate_count_requested": candidate_k,
        "total_results": len(results),
        "results": results,
    }


# --------------------------------------------------
# 9. RAG Tool: Ingest new research
# --------------------------------------------------

@mcp.tool()
def rag_ingest(
    title: str,
    url: str,
    content: str,
) -> dict:
    """
    Store research webpage content in ChromaDB.

    The content is chunked, embedded, and stored.
    """

    if not title.strip():
        raise ValueError("Title cannot be empty")

    if not content.strip():
        raise ValueError("Content cannot be empty")

    validate_public_url(url)

    if len(content) > 12000:
        content = content[:12000]

    rag = get_rag()

    count = rag.ingest_document(
        title=title,
        url=url,
        content=content,
    )

    return {
        "success": True,
        "title": title,
        "url": url,
        "chunks_created": count,
        "total_chunks": rag.vector_store.count(),
    }


# --------------------------------------------------
# 10. RAG Tool: Database statistics
# --------------------------------------------------

@mcp.tool()
def rag_stats() -> dict:
    """Get the number of chunks currently stored in ChromaDB."""

    rag = get_rag()

    return {
        "total_chunks": rag.vector_store.count(),
    }


# --------------------------------------------------
# 11. Start MCP server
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
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[
                "127.0.0.1:8000",
                "localhost:8000",
                urlparse(MCP_PUBLIC_URL).netloc,
            ],
        ),
    )
