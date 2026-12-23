# Search Agent

Search Agent is a Python prototype for evidence-based web research. It asks a
Cursor Cloud Agent to research a question using a separately hosted Web
Research MCP server, then prints the resulting report in the terminal.

## How it works

1. `agent.py` loads configuration from the repository's `.env` file.
2. It sends a research prompt and authenticated MCP server configuration to the
   Cursor API.
3. The Cursor Cloud Agent can use the MCP server's `web_search`,
   `search_news`, and `fetch_page` tools.
4. The script polls the agent run and prints its report when it finishes.

The research workflow and expected report format are in
`.cursor/skills/web-research/SKILL.md`.

## Requirements

- Python 3.10 or later
- A Cursor API key with access to Cursor Cloud Agents
- A publicly reachable HTTPS endpoint that forwards MCP traffic to the local
  Web Research MCP server

Install the Python dependencies from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Configuration

Create a `.env` file in the repository root:

```dotenv
CURSOR_API_KEY=your_cursor_api_key
MCP_AUTH_TOKEN=replace_with_a_long_random_secret
MCP_PUBLIC_URL=https://your-public-hostname
```

`MCP_PUBLIC_URL` is the public base URL, without the `/mcp` path. The agent
appends `/mcp` when it connects. Use the same `MCP_AUTH_TOKEN` for the MCP
server and the agent. Keep `.env` private; it is excluded from Git.

## Run web research

Start the MCP server from the repository root:

```powershell
python servers\web_search_server.py
```

The server listens on `127.0.0.1:8000`. Configure your HTTPS tunnel or
reverse proxy to forward the public URL in `MCP_PUBLIC_URL` to that local
server. Keep the token secret and expose only the intended MCP endpoint.

In a second terminal, activate the virtual environment if needed and run:

```powershell
python agent.py
```

Enter a research question when prompted. The script waits for the Cursor Cloud
Agent run (up to 10 minutes) and prints the report on completion.

## Repository layout

| Path | Purpose |
| --- | --- |
| `agent.py` | Main interactive Cursor Cloud Agent client for web research |
| `.cursor/skills/web-research/SKILL.md` | Research instructions and report structure |
| `servers/web_search_server.py` | Authenticated MCP web-search, news-search, and page-fetch tools |
| `servers/calculator_server.py` | Separate authenticated calculator MCP server |
| `clients/client.py` | Local MCP client example for the calculator server |
| `example.py` | Minimal Cursor Cloud Agent API example |
| `rag/` | Experimental document chunking, embedding, storage, and retrieval code |

## RAG prototype status

The `rag/` directory is separate from the main web-research workflow and is
not yet a ready-to-run feature. Its embedding and vector-store modules require
`sentence-transformers` and `chromadb`, which are not included in
`requirements.txt`; the current RAG demonstration also needs implementation
work before it can run successfully.

## Notes

- The MCP server uses a static bearer token from `MCP_AUTH_TOKEN`.
- `fetch_page` is intended for public HTTP(S) pages and rejects redirects and
  non-HTML/plain-text responses.
- `rag/test_rag.py` is a usage demonstration, not an automated test suite.
