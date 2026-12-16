from mcp.server import MCPServer
from .core import risks

server = MCPServer("accesslens")

@server.tool()
def top_risks(dataset: str = "domino", limit: int = 10) -> list[dict]:
    """Most unusual user-permission assignments. Datasets: domino, firewall."""
    return risks(dataset)[: max(1, min(limit, 50))]

@server.tool()
def user_access(dataset: str, user: int) -> list[dict]:
    """Every permission held by one user, most unusual first."""
    return [r for r in risks(dataset) if r["user"] == user]

if __name__ == "__main__":
    server.run()
