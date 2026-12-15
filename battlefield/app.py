"""Web server: pages, the QR code and the live WebSocket connections."""

import asyncio
import io
import json
import mimetypes
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

import segno
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.requests import HTTPConnection
from starlette.websockets import WebSocketDisconnect

from .game import MOVES, TURNS, Game
from .network import lan_addresses

# Some Windows registry settings report .js files as plain text, which makes
# browsers refuse to run them. Set the types explicitly.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")

PACKAGE_DIR = Path(__file__).parent
STATIC_DIR = PACKAGE_DIR / "static"  # anyone on the Wi-Fi may fetch these
DM_DIR = PACKAGE_DIR / "dm"          # only the laptop itself may fetch these

LOOPBACK_CLIENTS = {"127.0.0.1", "::1"}
LOOPBACK_NAMES = {"127.0.0.1", "localhost", "::1"}


def same_origin(conn: HTTPConnection) -> bool:
    """False if a page from some other website is making the request."""
    origin = conn.headers.get("origin")
    return origin is None or urlsplit(origin).netloc == conn.headers.get("host")


def is_dm(conn: HTTPConnection) -> bool:
    """The DM is whoever is browsing on the laptop that runs the server."""
    if conn.client is None or conn.client.host not in LOOPBACK_CLIENTS:
        return False
    host = urlsplit("//" + conn.headers.get("host", "")).hostname
    return host in LOOPBACK_NAMES and same_origin(conn)


def require_dm(request: Request) -> None:
    if not is_dm(request):
        raise HTTPException(403, "The DM screen is only available on the DM's laptop.")


class Client:
    def __init__(self, socket: WebSocket, dm: bool):
        self.socket = socket
        self.dm = dm
        self.outbox: asyncio.Queue[dict] = asyncio.Queue()


class Hub:
    """Tracks connected browsers and keeps each one up to date."""

    def __init__(self, game: Game):
        self.game = game
        self.clients: set[Client] = set()

    def state_for(self, client: Client) -> dict:
        if client.dm:
            players = sum(not c.dm for c in self.clients)
            return {"type": "state", "players": players, **self.game.view_for_dm()}
        return {"type": "state", **self.game.view_for_player("hero")}

    def broadcast_state(self) -> None:
        for client in self.clients:
            client.outbox.put_nowait(self.state_for(client))

    async def serve(self, socket: WebSocket, dm: bool) -> None:
        await socket.accept()
        client = Client(socket, dm)
        self.clients.add(client)
        # One sender per browser, so a phone with bad Wi-Fi never delays others.
        sender = asyncio.create_task(self._send_loop(client))
        self.broadcast_state()
        try:
            while True:
                message = await socket.receive()
                if message["type"] == "websocket.disconnect":
                    break
                self.handle(client, message.get("text"))
        except WebSocketDisconnect:
            pass
        finally:
            self.clients.discard(client)
            sender.cancel()
            self.broadcast_state()

    async def _send_loop(self, client: Client) -> None:
        try:
            while True:
                await client.socket.send_json(await client.outbox.get())
        except (WebSocketDisconnect, RuntimeError, OSError):
            pass  # the browser went away; serve() cleans up

    def handle(self, client: Client, text: str | None) -> None:
        """Act on one request from a browser, ignoring anything malformed."""
        try:
            message = json.loads(text or "")
            kind = message["type"]
            direction = message.get("direction")
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            return

        if kind == "ping":
            client.outbox.put_nowait({"type": "pong"})
        elif not client.dm and kind == "move" and isinstance(direction, str) and direction in MOVES:
            if self.game.move("hero", direction):
                self.broadcast_state()
            else:
                client.outbox.put_nowait({"type": "blocked", "message": "You can't move there"})
        elif not client.dm and kind == "turn" and isinstance(direction, str) and direction in TURNS:
            self.game.turn("hero", direction)
            self.broadcast_state()
        elif client.dm and kind == "set_border":
            side = message.get("side")
            x = message.get("x")
            y = message.get("y")
            border_kind = message.get("kind")
            if (
                isinstance(side, str)
                and isinstance(x, int)
                and isinstance(y, int)
                and isinstance(border_kind, str)
                and self.game.set_border(side, x, y, border_kind)
            ):
                self.broadcast_state()
        elif client.dm and kind == "add_token":
            name = message.get("name")
            x = message.get("x")
            y = message.get("y")
            color = message.get("color")
            hidden = message.get("hidden", False)
            if (
                isinstance(name, str)
                and isinstance(x, int)
                and isinstance(y, int)
                and isinstance(color, str)
                and isinstance(hidden, bool)
                and self.game.add_token(name, x, y, color, hidden)
            ):
                self.broadcast_state()
        elif client.dm and kind == "remove_token":
            token_id = message.get("token_id")
            if isinstance(token_id, str) and self.game.remove_token(token_id):
                self.broadcast_state()
        elif client.dm and kind == "move_token":
            token_id = message.get("token_id")
            x = message.get("x")
            y = message.get("y")
            if (
                isinstance(token_id, str)
                and isinstance(x, int)
                and isinstance(y, int)
                and self.game.move_token(token_id, x, y)
            ):
                self.broadcast_state()
        elif client.dm and kind == "set_token_hidden":
            token_id = message.get("token_id")
            hidden = message.get("hidden")
            if (
                isinstance(token_id, str)
                and isinstance(hidden, bool)
                and self.game.set_token_hidden(token_id, hidden)
            ):
                self.broadcast_state()


def create_app(game: Game | None = None, port: int = 8000, open_browser: bool = False) -> FastAPI:
    hub = Hub(game or Game(save_path=PACKAGE_DIR.parent / "battlefield_state.json"))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if open_browser:
            url = f"http://127.0.0.1:{port}/dm"
            asyncio.get_running_loop().call_later(0.5, webbrowser.open, url)
        yield

    # The built-in API docs load files from the internet, so turn them off.
    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def always_revalidate(request: Request, call_next):
        # Without this, phones can keep running old code after an update.
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-cache"
        return response

    def player_urls() -> list[str]:
        return [f"http://{address}:{port}/" for address in lan_addresses()]

    @app.get("/")
    def player_page():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/dm")
    def dm_page(request: Request):
        require_dm(request)
        return FileResponse(DM_DIR / "dm.html")

    @app.get("/dm/dm.js")
    def dm_script(request: Request):
        require_dm(request)
        return FileResponse(DM_DIR / "dm.js", media_type="text/javascript")

    @app.get("/dm/urls")
    def dm_urls(request: Request):
        require_dm(request)
        return {"urls": player_urls()}

    @app.get("/dm/qr.svg")
    def dm_qr(request: Request, url: str):
        require_dm(request)
        if url not in player_urls():
            raise HTTPException(404)
        image = io.BytesIO()
        segno.make(url, error="m").save(image, kind="svg", scale=8, border=3, light="#ffffff")
        return Response(image.getvalue(), media_type="image/svg+xml")

    @app.websocket("/ws/player")
    async def player_socket(socket: WebSocket):
        if not same_origin(socket):
            await socket.close(code=1008)
            return
        await hub.serve(socket, dm=False)

    @app.websocket("/ws/dm")
    async def dm_socket(socket: WebSocket):
        if not is_dm(socket):
            await socket.close(code=1008)
            return
        await hub.serve(socket, dm=True)

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app
