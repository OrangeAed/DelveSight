"""Game state and rules. No web code in here, so it is easy to test.

The server owns this state. Browsers only send requests ("step forward") and
receive whatever the view_for_* methods hand them.
"""

from dataclasses import asdict, dataclass

# Facing: 0 = north, then clockwise in 45 degree steps (1 = north-east, ...).
# Each entry is the (dx, dy) of one square in that direction; y grows southward.
COMPASS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]

# Movement is relative to where the token is facing, in 45 degree steps.
MOVES = {"forward": 0, "right": 2, "back": 4, "left": 6}
TURNS = {"left": -1, "right": 1}


@dataclass
class Token:
    id: str
    name: str
    x: int
    y: int
    facing: int = 0
    color: str = "#e0704f"


class Game:
    def __init__(self, width: int = 12, height: int = 12):
        self.width = width
        self.height = height
        # Milestone 1 has a single test token that every phone controls.
        hero = Token(id="hero", name="Hero", x=width // 2, y=height // 2)
        self.tokens = {hero.id: hero}

    def move(self, token_id: str, direction: str) -> bool:
        """Step one square. Returns False if the step is not allowed."""
        token = self.tokens[token_id]
        dx, dy = COMPASS[(token.facing + MOVES[direction]) % 8]
        x, y = token.x + dx, token.y + dy
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        token.x, token.y = x, y
        return True

    def turn(self, token_id: str, direction: str) -> None:
        token = self.tokens[token_id]
        token.facing = (token.facing + TURNS[direction]) % 8

    def view_for_player(self, token_id: str) -> dict:
        """Everything one player's device is allowed to know.

        Line-of-sight filtering will happen here (milestone 4), so hidden things
        never leave the laptop.
        """
        return self._snapshot()

    def view_for_dm(self) -> dict:
        return self._snapshot()

    def _snapshot(self) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "tokens": [asdict(token) for token in self.tokens.values()],
        }
