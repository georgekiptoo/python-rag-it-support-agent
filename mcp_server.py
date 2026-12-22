
import sys
from contextlib import redirect_stdout
from mcp.server import MCPServer

with redirect_stdout(sys.stderr):
    from ai_agent import semantic_search, knowledge_base

mcp = MCPServer("IT Support Agent")


@mcp.tool()
def search_documentation(question: str) -> list[str]:
    """Search IT support documentation using semantic similarity."""
    return semantic_search(question)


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

