import pytest
from pathlib import Path

from battlefield.game import Game
from battlefield.network import rank_addresses


def hero(game):
    return game.tokens["hero"]


@pytest.mark.parametrize(
    "facing, direction, offset",
    [
        (0, "forward", (0, -1)),
        (0, "back", (0, 1)),
        (0, "left", (-1, 0)),
        (0, "right", (1, 0)),
        (1, "forward", (1, -1)),  # facing north-east steps diagonally
        (2, "forward", (1, 0)),
        (2, "left", (0, -1)),
        (5, "right", (-1, -1)),
    ],
)
def test_moves_are_relative_to_facing(facing, direction, offset):
    game = Game()
    hero(game).facing = facing
    x, y = hero(game).x, hero(game).y
    assert game.move("hero", direction)
    assert (hero(game).x - x, hero(game).y - y) == offset


def test_cannot_leave_the_map():
    game = Game()
    hero(game).x, hero(game).y, hero(game).facing = 0, 0, 7
    assert not game.move("hero", "forward")
    assert (hero(game).x, hero(game).y) == (0, 0)


def test_turning_wraps_around():
    game = Game()
    game.turn("hero", "left")
    assert hero(game).facing == 7
    game.turn("hero", "right")
    assert hero(game).facing == 0


def test_home_wifi_is_offered_before_virtual_and_vpn_adapters():
    found = ["10.8.0.2", "172.20.0.1", "192.168.56.1", "192.168.1.23", "127.0.0.1", "169.254.3.3"]
    ranked = rank_addresses(found, default="10.8.0.2")
    assert ranked == ["192.168.1.23", "10.8.0.2", "172.20.0.1", "192.168.56.1"]


@pytest.mark.parametrize("kind", ["wall", "window"])
def test_wall_and_window_blocks_movement(kind):
    game = Game(width=4, height=4)
    hero(game).x, hero(game).y, hero(game).facing = 1, 1, 0
    assert game.set_border("h", 1, 1, kind)
    assert not game.move("hero", "forward")
    assert (hero(game).x, hero(game).y) == (1, 1)


def test_closed_door_blocks_movement_and_open_door_allows_it():
    game = Game(width=4, height=4)
    hero(game).x, hero(game).y, hero(game).facing = 1, 1, 0
    assert game.set_border("h", 1, 1, "door")
    assert not game.move("hero", "forward")
    assert game.set_border("h", 1, 1, "door")
    assert game.move("hero", "forward")
    assert (hero(game).x, hero(game).y) == (1, 0)


def test_hidden_tokens_are_excluded_from_players_not_dm():
    game = Game()
    token = game.add_token("Goblin", 3, 4, hidden=True)
    assert token is not None
    assert all(item["id"] != token.id for item in game.view_for_player("hero")["tokens"])
    assert any(item["id"] == token.id for item in game.view_for_dm()["tokens"])
    assert next(
        item for item in game.view_for_dm()["tokens"] if item["id"] == token.id
    )["hidden"] is True


def test_token_crud_and_save_reload(tmp_path: Path):
    save_path = tmp_path / "map.json"
    game = Game(width=6, height=5, save_path=save_path)
    token = game.add_token("Orc", 2, 3, "#123456", True)
    assert token is not None
    assert game.move_token(token.id, 4, 2)
    assert game.set_border("v", 4, 2, "door")

    restored = Game(width=6, height=5, save_path=save_path)
    assert restored.tokens[token.id].name == "Orc"
    assert (restored.tokens[token.id].x, restored.tokens[token.id].y) == (4, 2)
    assert restored.tokens[token.id].hidden is True
    assert restored.borders["v:4:2"]["kind"] == "door"
