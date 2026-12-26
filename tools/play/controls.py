"""Translate focused window events into the game's 640 × 480 input area."""

from dataclasses import dataclass
from string import ascii_lowercase, digits
from time import monotonic

from tools.lab.session import require


@dataclass(frozen=True)
class Viewport:
    left: int
    top: int
    width: int
    height: int
    wide: bool = False

    @classmethod
    def inside(cls, width, height, *, wide=False):
        x, y = (16, 9) if wide else (4, 3)
        factor = min(width // x, height // y)
        require(factor >= 1, "Window is too small")
        w, h = x * factor, y * factor
        return cls((width - w) // 2, (height - h) // 2, w, h, wide)

    @property
    def safe(self):
        # Exact integer edges because wide viewports are multiples of 16.
        if not self.wide:
            return self
        margin = self.width // 8
        return Viewport(self.left + margin, self.top, self.width - 2 * margin, self.height)

    def target(self, pos):
        if self.wide:
            return self.safe.target(pos)
        x, y = pos[0] - self.left, pos[1] - self.top
        if not (0 <= x < self.width and 0 <= y < self.height):
            return None
        return x * 640 // self.width, y * 480 // self.height


class Input:
    """Hold brief clicks through one or more input polls. Reset immediately on focus loss."""

    def __init__(self, send, hold=0.080):
        self.send = send
        self.hold = hold
        self.until = {}
        self.pending = set()
        self.delta = [0, 0]

    def _change(self, pair, down):
        kind, number = pair
        self.send(f"key {int(down)} {number}" if kind == "key" else f"button {number} {int(down)}")

    def press(self, kind, number, down, now=None):
        now = monotonic() if now is None else now
        pair = kind, number
        if down:
            if pair in self.pending:
                self._up(pair)
            if pair not in self.until:
                self._change(pair, True)
                self.until[pair] = now + self.hold
        elif pair in self.until:
            if now >= self.until[pair]:
                self._up(pair)
            else:
                self.pending.add(pair)

    def _up(self, pair):
        self.pending.discard(pair)
        del self.until[pair]
        self._change(pair, False)

    def tick(self, now=None):
        now = monotonic() if now is None else now
        for pair in tuple(self.pending):
            if now >= self.until[pair]:
                self._up(pair)

    def point(self, viewport, pos):
        hit = viewport.target(pos)
        if hit is None:
            return False
        self.send(f"move {hit[0]} {hit[1]}")
        return True

    def look(self, viewport, delta):
        # Keep subpixel travel so slow tracking on a high-resolution display still works.
        dx, dy = self.delta
        dx += delta[0] * 640 / viewport.safe.width
        dy += delta[1] * 480 / viewport.height
        self.delta = [dx - int(dx), dy - int(dy)]
        x, y = max(-320, min(319, int(dx))), max(-240, min(239, int(dy)))
        if x or y:
            self.send(f"look {x} {y}")

    def reset(self):
        self.pending.clear()
        self.until.clear()
        self.delta = [0, 0]
        self.send("reset")


def keymap(pg):
    keys = {c: c for c in ascii_lowercase + digits}
    keys.update({f"F{i}": f"F{i}" for i in range(1, 13)})
    keys.update({f"KP{i}": f"KP_{i}" for i in range(10)})
    keys.update(
        {
            "SPACE": "space",
            "TAB": "Tab",
            "RETURN": "Return",
            "ESCAPE": "Escape",
            "BACKSPACE": "BackSpace",
            "LSHIFT": "Shift_L",
            "RSHIFT": "Shift_R",
            "LALT": "Alt_L",
            "RALT": "Alt_R",
            "LCTRL": "Control_L",
            "RCTRL": "Control_R",
            "UP": "Up",
            "LEFT": "Left",
            "RIGHT": "Right",
            "DOWN": "Down",
            "HOME": "Home",
            "END": "End",
            "PAGEUP": "Prior",
            "PAGEDOWN": "Next",
            "INSERT": "Insert",
            "DELETE": "Delete",
            "PAUSE": "Pause",
            "CAPSLOCK": "Caps_Lock",
            "SCROLLLOCK": "Scroll_Lock",
            "NUMLOCK": "Num_Lock",
            "LEFTBRACKET": "bracketleft",
            "RIGHTBRACKET": "bracketright",
            "BACKQUOTE": "grave",
            "SLASH": "slash",
            "SEMICOLON": "semicolon",
            "QUOTE": "apostrophe",
            "BACKSLASH": "backslash",
            "EQUALS": "equal",
            "MINUS": "minus",
            "COMMA": "comma",
            "PERIOD": "period",
            "KP_ENTER": "KP_Enter",
            "KP_PLUS": "KP_Add",
            "KP_MINUS": "KP_Subtract",
            "KP_DIVIDE": "KP_Divide",
            "KP_MULTIPLY": "KP_Multiply",
            "KP_PERIOD": "KP_Decimal",
        }
    )
    return {getattr(pg, "K_" + k): v for k, v in keys.items() if hasattr(pg, "K_" + k)}
