import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MCP_SERVER_URL = "http://localhost:8000/mcp"

async def main():
    # 1. Connect to MCP server
    print(f"Connecting to MCP server at {MCP_SERVER_URL}...")

    async with streamable_http_client(MCP_SERVER_URL) as (
        read_stream,
        write_stream,
    ):
        # 2. Create MCP client session
        async with ClientSession(
            read_stream,
            write_stream,
        ) as session:
            # 3. Initialize connection
            await session.initialize()

            print("Connected successfully!\n")

            # 4. Discover available tools
            print("Available MCP tools:")

            tool_result = await session.list_tools()

            for tool in tool_result.tools:
                print(f"\nTool: {tool.name}")
                print(f"Description: {tool.description}")
                print(f"Input schema: {tool.input_schema}")

            # 5. Excute add tool
            print("\nCalling add(10, 20)...")

            result = await session.call_tool(
                "add",
                arguments={
                    "a": 10,
                    "b": 20,
                }
            )

            # 6. Process result
            if result.is_error:
                print("Tool execution failed!")

            else:
                print("Result:")

                for content in result.content:
                    if hasattr(content, "text"):
                        print(content.text)

            # 7. Execute multiply tool
            print("\nCalling multiply(10, 20)...")

            result = await session.call_tool(
                "multiply",
                arguments={
                    "a": 10,
                    "b": 20,       
                }
            )

            for content in result.content:
                if hasattr(content, "text"):
                    print(content.text)

if __name__ == "__main__":
    asyncio.run(main())
