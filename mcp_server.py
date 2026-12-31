
import sys
from contextlib import redirect_stdout
from mcp.server import MCPServer
import requests

with redirect_stdout(sys.stderr):
    from ai_agent import semantic_search, knowledge_base

mcp = MCPServer("IT Support Agent")



@mcp.tool()
def search_documentation(question: str) -> list[str]:
    """Search IT support documentation using semantic similarity."""
    return semantic_search(question)

@mcp.tool()
def check_github_status() -> str:
    """Check whether GitHub's services are working."""
    url = "https://www.githubstatus.com/api/v2/status.json"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        description = response.json()["status"]["description"]
    except (requests.exceptions.RequestException, KeyError, ValueError):
        return "GitHub status: could not be checked."
    return f"GitHub status: {description}."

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

