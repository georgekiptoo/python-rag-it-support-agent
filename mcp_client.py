import asyncio
import sys
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters


server_params = StdioServerParameters(
    command=sys.executable,
    args=["mcp_server.py"]
)
async def main():
    async with Client(server_params) as client:
        tools = await client.list_tools()

        for tool in tools.tools:
            print(f"Tool: {tool.name} - {tool.description}")

        result = await client.call_tool(
            "fetch_external_post",
            {"post_id": 1}
        )
        print("\nExternal API response:")
        print(result)

async def call_mcp_tool(tool_name, arguments):
    async with Client(server_params) as client:
        result = await client.call_tool(tool_name, arguments)
        return result.content[0].text


if __name__ == "__main__":
    asyncio.run(main())
