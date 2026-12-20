import os
import hmac
from urllib.parse import urlsplit

from dotenv import load_dotenv
from pydantic import AnyHttpUrl

from mcp.server import MCPServer
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings

# Load environment variables
load_dotenv()

MCP_AUTH_TOKEN = os.getenv("MCP_AUTH_TOKEN")
MCP_PUBLIC_URL = os.getenv("MCP_PUBLIC_URL", "").rstrip("/")

if not MCP_AUTH_TOKEN or not MCP_PUBLIC_URL:
    raise ValueError("MCP_AUTH_TOKEN and MCP_PUBLIC_URL are required")

RESOURCE_URL = f"{MCP_PUBLIC_URL}/mcp"
PUBLIC_URL = urlsplit(MCP_PUBLIC_URL)
PUBLIC_HOST = PUBLIC_URL.netloc
PUBLIC_ORIGIN = f"{PUBLIC_URL.scheme}://{PUBLIC_URL.netloc}"

# Verify incoming  Bearer tokens
class StaticTokenVerifier(TokenVerifier):

    async def verify_token(self, token: str) -> AccessToken| None:

        if hmac.compare_digest(token, MCP_AUTH_TOKEN):
            return AccessToken(
                token=token,
                client_id="cusor-clould-agent",
                scopes=["calculator:use"],
                resource=RESOURCE_URL,
            )

        return None


# Create authenticated MCP server
mcp = MCPServer(
    "Calculotor",
    token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("https://auth.example.com"),
        resource_server_url=AnyHttpUrl(RESOURCE_URL),
        required_scopes=["calculator:use"],
        validate_token_resource=True,
    )
)



@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers together."""
    return a + b

@mcp.tool()
def subtract(a: float, b: float) -> float:
    """Subtract two numbers."""
    return a - b

@mcp.tool()
def divide(a: float, b: float) -> float:
    """Divide two numbers."""
    if b == 0:
        raise ValueError("Cannot divide by zero.")

    return a / b

@mcp.tool()
def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b

if __name__ == "__main__":

    print("Starting Calculator MCP Server...")
    print(f"Public URL: {MCP_PUBLIC_URL}")

    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8000,
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            allowed_hosts=[
                PUBLIC_HOST,
                "localhost:8000",
                "127.0.0.1:8000",
            ],
            allowed_origins=[PUBLIC_ORIGIN],
        ),
    )