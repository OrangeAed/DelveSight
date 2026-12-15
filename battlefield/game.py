"""Game state and rules. No web code in here, so it is easy to test.

The server owns this state. Browsers only send requests ("step forward") and
receive whatever the view_for_* methods hand them.
"""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
import uuid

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
    hidden: bool = False


class Game:
    def __init__(
        self,
        width: int = 12,
        height: int = 12,
        save_path: str | Path | None = None,
    ):
        self.width = width
        self.height = height
        self.save_path = Path(save_path) if save_path else None
        self.borders: dict[str, dict] = {}
        self.tokens: dict[str, Token] = {}
        if self.save_path and self.save_path.exists():
            self.load()
        if "hero" not in self.tokens:
            hero = Token(id="hero", name="Hero", x=width // 2, y=height // 2)
            self.tokens[hero.id] = hero

    def move(self, token_id: str, direction: str) -> bool:
        """Step one square. Returns False if the step is not allowed."""
        token = self.tokens[token_id]
        dx, dy = COMPASS[(token.facing + MOVES[direction]) % 8]
        x, y = token.x + dx, token.y + dy
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        if not self.can_cross(token.x, token.y, dx, dy):
            return False
        token.x, token.y = x, y
        self.save()
        return True

    def turn(self, token_id: str, direction: str) -> None:
        token = self.tokens[token_id]
        token.facing = (token.facing + TURNS[direction]) % 8
        self.save()

    def can_cross(self, x: int, y: int, dx: int, dy: int) -> bool:
        crossed = []
        if dx:
            border_x = x + 1 if dx > 0 else x
            crossed.append(f"v:{border_x}:{y}")
        if dy:
            border_y = y + 1 if dy > 0 else y
            crossed.append(f"h:{x}:{border_y}")

        for key in crossed:
            border = self.borders.get(key)
            if border is None:
                continue
            kind = border["kind"]
            if kind in {"wall", "window"}:
                return False
            if kind == "door" and not border.get("open", False):
                return False
        return True

    def set_border(self, side: str, x: int, y: int, kind: str) -> bool:
        if side not in {"h", "v"}:
            return False
        if not (0 <= x <= (self.width - 1 if side == "h" else self.width)):
            return False
        if not (0 <= y <= (self.height if side == "h" else self.height - 1)):
            return False
        if kind not in {"wall", "window", "door", "erase"}:
            return False

        key = f"{side}:{x}:{y}"
        if kind == "erase":
            self.borders.pop(key, None)
        elif kind == "door" and key in self.borders and self.borders[key]["kind"] == "door":
            self.borders[key]["open"] = not self.borders[key].get("open", False)
        else:
            self.borders[key] = {"kind": kind, "open": False} if kind == "door" else {"kind": kind}
        self.save()
        return True

    def add_token(
        self,
        name: str,
        x: int,
        y: int,
        color: str = "#e0704f",
        hidden: bool = False,
        token_id: str | None = None,
    ) -> Token | None:
        name = name.strip()
        if not name or not (0 <= x < self.width and 0 <= y < self.height):
            return None
        token = Token(
            id=token_id or f"token-{uuid.uuid4().hex[:8]}",
            name=name[:40],
            x=x,
            y=y,
            color=color[:20],
            hidden=hidden,
        )
        self.tokens[token.id] = token
        self.save()
        return token

    def remove_token(self, token_id: str) -> bool:
        if token_id == "hero" or token_id not in self.tokens:
            return False
        del self.tokens[token_id]
        self.save()
        return True

    def move_token(self, token_id: str, x: int, y: int) -> bool:
        token = self.tokens.get(token_id)
        if token is None or not (0 <= x < self.width and 0 <= y < self.height):
            return False
        token.x, token.y = x, y
        self.save()
        return True

    def set_token_hidden(self, token_id: str, hidden: bool) -> bool:
        token = self.tokens.get(token_id)
        if token is None:
            return False
        token.hidden = hidden
        self.save()
        return True

    def view_for_player(self, token_id: str) -> dict:
        """Everything one player's device is allowed to know.

        Line-of-sight filtering will happen here (milestone 4), so hidden things
        never leave the laptop.
        """
        return self._snapshot(include_hidden=False)

    def view_for_dm(self) -> dict:
        return self._snapshot(include_hidden=True)

    def _snapshot(self, include_hidden: bool) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "tokens": [
                asdict(token)
                for token in self.tokens.values()
                if include_hidden or not token.hidden
            ],
            "borders": [
                {"side": key.split(":")[0], "x": int(key.split(":")[1]),
                 "y": int(key.split(":")[2]), **border}
                for key, border in sorted(self.borders.items())
            ],
        }

    def save(self) -> None:
        if not self.save_path:
            return
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.save_path.with_suffix(self.save_path.suffix + ".tmp")
        data = {
            "width": self.width,
            "height": self.height,
            "tokens": [asdict(token) for token in self.tokens.values()],
            "borders": self.borders,
        }
        temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temp.replace(self.save_path)

    def load(self) -> None:
        if not self.save_path:
            return
        try:
            data = json.loads(self.save_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"Could not load saved map {self.save_path}: {exc}", file=sys.stderr)
            return
        if not isinstance(data, dict):
            print(f"Could not load saved map {self.save_path}: invalid JSON object", file=sys.stderr)
            return

        saved_width = data.get("width")
        saved_height = data.get("height")
        if isinstance(saved_width, int) and isinstance(saved_height, int):
            self.width, self.height = saved_width, saved_height

        saved_tokens = data.get("tokens")
        if isinstance(saved_tokens, list):
            for item in saved_tokens:
                if not isinstance(item, dict):
                    continue
                try:
                    token = Token(
                        id=str(item["id"]),
                        name=str(item["name"]),
                        x=int(item["x"]),
                        y=int(item["y"]),
                        facing=int(item.get("facing", 0)),
                        color=str(item.get("color", "#e0704f")),
                        hidden=bool(item.get("hidden", False)),
                    )
                except (KeyError, TypeError, ValueError):
                    continue
                if 0 <= token.x < self.width and 0 <= token.y < self.height:
                    self.tokens[token.id] = token

        saved_borders = data.get("borders")
        if isinstance(saved_borders, dict):
            for key, border in saved_borders.items():
                if not isinstance(key, str) or not isinstance(border, dict):
                    continue
                parts = key.split(":")
                if len(parts) != 3:
                    continue
                side, x_text, y_text = parts
                kind = border.get("kind")
                if side not in {"h", "v"} or kind not in {"wall", "window", "door"}:
                    continue
                try:
                    x, y = int(x_text), int(y_text)
                except ValueError:
                    continue
                if self.set_border(side, x, y, kind):
                    if kind == "door":
                        self.borders[key]["open"] = bool(border.get("open", False))
