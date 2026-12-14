import pytest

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
