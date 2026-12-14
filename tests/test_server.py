"""Server behaviour, including who is allowed to reach the DM screen."""

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from battlefield.app import create_app

LAPTOP = ("127.0.0.1", 50000)
PHONE = ("192.168.1.50", 50000)
DM_PATHS = ["/dm", "/dm/dm.js", "/dm/urls", "/dm/qr.svg?url=x"]


def browser(app, address, host):
    return TestClient(app, client=address, base_url=f"http://{host}")


def next_state(socket, until=lambda state: True):
    while True:
        message = socket.receive_json()
        if message["type"] == "state" and until(message):
            return message


@pytest.mark.parametrize("path", DM_PATHS)
def test_players_cannot_fetch_dm_pages(path):
    phone = browser(create_app(), PHONE, "192.168.1.23:8000")
    assert phone.get(path).status_code == 403


@pytest.mark.parametrize("path", DM_PATHS)
def test_faked_headers_do_not_make_a_phone_the_dm(path):
    phone = browser(create_app(), PHONE, "127.0.0.1:8000")
    assert phone.get(path, headers={"X-Forwarded-For": "127.0.0.1"}).status_code == 403


def test_players_cannot_open_the_dm_socket():
    phone = browser(create_app(), PHONE, "192.168.1.23:8000")
    with pytest.raises(WebSocketDisconnect):
        with phone.websocket_connect("/ws/dm") as socket:
            socket.receive_json()


@pytest.mark.parametrize("path", ["/ws/dm", "/ws/player"])
def test_other_websites_cannot_open_sockets(path):
    laptop = browser(create_app(), LAPTOP, "127.0.0.1:8000")
    with pytest.raises(WebSocketDisconnect):
        headers = {"Origin": "http://evil.example", "Host": "127.0.0.1:8000"}
        with laptop.websocket_connect(path, headers=headers) as socket:
            socket.receive_json()


def test_laptop_gets_the_dm_screen():
    laptop = browser(create_app(), LAPTOP, "127.0.0.1:8000")
    assert laptop.get("/dm").status_code == 200
    script = laptop.get("/dm/dm.js")
    assert script.headers["content-type"].startswith("text/javascript")


def test_a_phone_move_reaches_the_dm_and_survives_reconnecting():
    app = create_app()
    laptop = browser(app, LAPTOP, "127.0.0.1:8000")
    phone = browser(app, PHONE, "192.168.1.23:8000")
    with laptop, laptop.websocket_connect("/ws/dm", headers={"Host": "127.0.0.1:8000"}) as dm:
        start = next_state(dm)["tokens"][0]
        headers = {"Host": "192.168.1.23:8000"}
        with phone.websocket_connect("/ws/player", headers=headers) as player:
            assert next_state(dm, lambda s: s["players"] == 1)
            player.send_json({"type": "move", "direction": "forward"})
            seen = next_state(dm, lambda s: s["tokens"][0]["y"] != start["y"])
            assert seen["tokens"][0]["y"] == start["y"] - 1
        next_state(dm, lambda s: s["players"] == 0)
        with phone.websocket_connect("/ws/player", headers=headers) as player:
            assert next_state(player)["tokens"][0]["y"] == start["y"] - 1


@pytest.mark.parametrize(
    "junk",
    ["", "nonsense", "[]", "5", "{}", '{"type": "move"}', '{"type": "move", "direction": []}',
     '{"type": "move", "direction": "up"}', "[" * 2000],
)
def test_junk_messages_are_ignored(junk):
    phone = browser(create_app(), PHONE, "192.168.1.23:8000")
    with phone.websocket_connect("/ws/player", headers={"Host": "192.168.1.23:8000"}) as player:
        next_state(player)
        player.send_text(junk)
        player.send_bytes(b"\x00\x01")
        player.send_json({"type": "ping"})
        assert player.receive_json() == {"type": "pong"}
