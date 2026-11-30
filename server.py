"""Remote MCP endpoint for Chess Laboratory."""
import asyncio, hmac, json, os
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from analysis_core import AnalysisError, analyze_pgn

mcp = FastMCP("Chess Laboratory", stateless_http=True)

@mcp.tool()
async def analyze_chess_game(pgn: str, depth: int = 15) -> str:
    """Analyze a complete chess game from PGN with Stockfish 19.

    Returns best move, played move, evaluation before/after, centipawn loss,
    move classification, and a clearly labelled custom accuracy estimate.
    Depth must be between 8 and 20.
    """
    try:
        result = await asyncio.to_thread(analyze_pgn, pgn, depth)
        return json.dumps(result, ensure_ascii=False)
    except AnalysisError as exc:
        return json.dumps({"error": str(exc)})
    except Exception:
        return json.dumps({"error": "Analysis could not be completed. Try a shorter PGN or lower depth."})

async def health(request):
    return JSONResponse({"status": "ok", "service": "Chess Laboratory"})

class TokenAuthMiddleware:
    """Protect MCP requests with a Render environment secret; leave health public."""
    def __init__(self, app):
        self.app = app
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("path") != "/healthz":
            expected = os.getenv("MCP_API_TOKEN", "")
            headers = dict(scope.get("headers", []))
            auth = headers.get(b"authorization", b"").decode("latin1")
            supplied = auth[7:] if auth.lower().startswith("bearer ") else headers.get(b"x-api-key", b"").decode("latin1")
            if not expected:
                response = JSONResponse({"error": "Server authentication has not been configured."}, status_code=503)
                await response(scope, receive, send)
                return
            if not hmac.compare_digest(supplied, expected):
                response = JSONResponse({"error": "Unauthorized"}, status_code=401)
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)

mcp_asgi = mcp.streamable_http_app()
app = Starlette(
    routes=[Route("/healthz", health, methods=["GET"]), Mount("/", app=mcp_asgi)],
    lifespan=lambda app: mcp.session_manager.run(),
    middleware=[Middleware(TokenAuthMiddleware)],
)
