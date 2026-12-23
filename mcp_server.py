
import sys
from contextlib import redirect_stdout
from mcp.server import MCPServer
import requests

with redirect_stdout(sys.stderr):
    from ai_agent import semantic_search, knowledge_base

mcp = MCPServer("IT Support Agent")

def get_external_post(post_id: int) -> dict:
    """Retrieve a sample post from an external API."""
    url = f"https://jsonplaceholder.typicode.com/posts/{post_id}"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


@mcp.tool()
def search_documentation(question: str) -> list[str]:
    """Search IT support documentation using semantic similarity."""
    return semantic_search(question)

@mcp.tool()
def fetch_external_post(post_id: int) -> dict:
    """Retrieve a post from an external API."""
    return get_external_post(post_id)


@mcp.resource("docs://knowledge-base", mime_type="text/plain")
def get_knowledge_base() -> str:
    """Provide the complete IT support knowledge base."""
    return "\n".join(knowledge_base)

@mcp.prompt()
def troubleshooting_prompt(question: str) -> str:
    """Generate a reusable IT troubleshooting prompt."""
    return f"""
    You are an IT support assistant.
    Use the available documentation to investigate the issue.
    Explain the likely cause and recommend troubleshooting steps.

    User's issue: {question}
    """


if __name__ == "__main__":
    mcp.run()

