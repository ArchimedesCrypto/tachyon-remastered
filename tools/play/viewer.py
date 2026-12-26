"""An SDL client for one local, unprivileged flight desktop."""

from io import BytesIO
import os
import sys
from time import monotonic

from tools.lab.session import require
from .controls import Input, Viewport, keymap
from .transport import Bridge, CHANNELS, RATE


def sdl():
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    try:
        import pygame as pg
    except ImportError as exc:
        raise RuntimeError("Install tools/play/requirements.txt in a local environment first") from exc
    return pg


class Window:
    def __init__(self, pg, desk, bridge, *, uhd, study, volume):
        self.pg = pg
        self.desk = desk
        self.bridge = bridge
        self.controls = Input(bridge.send, 0.126 if uhd else 0.076)
        self.keys = keymap(pg)
        self.aim = False
        self.study = study
        self.full = False
        self.focus = True
        self.frame = None
        self.start = monotonic()
        self.clock = pg.time.Clock()
        self.count = self.chunks = 0
        self.restarts = 0
        self.channel = pg.mixer.Channel(0) if volume else None
        if self.channel:
            self.channel.set_volume(volume / 100)
        w, h = pg.display.get_desktop_sizes()[0]
        self.aspect = (16, 9) if bridge.wide else (4, 3)
        x, y = self.aspect
        factor = max(1, min((w - 70) // x, (h - 110) // y, (1920 if uhd else 1280) // x))
        self.size = (factor * x, factor * y)
        self.screen = pg.display.set_mode(self.size, pg.RESIZABLE)
        self.viewport = Viewport.inside(*self.screen.get_size(), wide=self.bridge.wide)
        self.title()
        self.loading()
        if self.channel:
            self.bridge.start(self.play_audio)

    def title(self):
        mode = "Flight mouse" if self.aim else "Menu mouse"
        look = "Kite" if self.study else "Original"
        self.pg.display.set_caption(
            f"Tachyon   /   {look}   /   {mode}    ·    Ctrl+M  Mouse    Ctrl+R  Art    Ctrl+Enter  Window"
        )

    def loading(self):
        pg = self.pg
        self.screen.fill((9, 18, 25))
        if pg.font.get_init():
            text = pg.font.Font(None, 26).render(
                "Connecting to your flight desktop", True, (182, 215, 221)
            )
            self.screen.blit(text, text.get_rect(center=self.screen.get_rect().center))
        pg.display.flip()

    def grab(self, value):
        self.controls.reset()
        self.aim = bool(value)
        self.pg.event.set_grab(self.aim)
        self.pg.mouse.set_visible(not self.aim)
        self.pg.mouse.get_rel()
        self.title()

    def window_mode(self):
        pg = self.pg
        self.grab(False)
        if not self.full:
            self.size = self.screen.get_size()
            self.screen = pg.display.set_mode(pg.display.get_desktop_sizes()[0], pg.NOFRAME)
        else:
            self.screen = pg.display.set_mode(self.size, pg.RESIZABLE)
        self.full = not self.full
        self.viewport = Viewport.inside(*self.screen.get_size(), wide=self.bridge.wide)
        self.draw()

    def event(self, e):
        pg = self.pg
        if e.type in (pg.QUIT, pg.WINDOWCLOSE):
            return False
        if e.type in (pg.WINDOWFOCUSLOST, pg.WINDOWMINIMIZED):
            self.focus = False
            self.grab(False)
        elif e.type == pg.WINDOWFOCUSGAINED:
            self.focus = True
        elif e.type in (pg.WINDOWSIZECHANGED, pg.WINDOWRESIZED):
            w, h = self.screen.get_size()
            if w >= self.aspect[0] and h >= self.aspect[1]:
                self.viewport = Viewport.inside(w, h, wide=self.bridge.wide)
                self.draw()
        elif not self.focus:
            return True
        elif e.type in (pg.KEYDOWN, pg.KEYUP):
            down = e.type == pg.KEYDOWN
            if down and getattr(e, "repeat", False):
                return True
            if down and e.mod & pg.KMOD_CTRL:
                if e.key == pg.K_m:
                    self.grab(not self.aim)
                    return True
                if e.key == pg.K_RETURN:
                    self.window_mode()
                    return True
                if e.key == pg.K_r:
                    self.controls.reset()
                    self.desk.artwork("off" if self.study else "on")
                    self.study = not self.study
                    self.title()
                    return True
            name = self.keys.get(e.key)
            if name:
                self.controls.press("key", name, down)
        elif e.type == pg.MOUSEMOTION:
            if self.aim:
                self.controls.look(self.viewport, e.rel)
            else:
                self.controls.point(self.viewport, e.pos)
        elif e.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP) and 1 <= e.button <= 3:
            down = e.type == pg.MOUSEBUTTONDOWN
            if down and not self.aim and not self.controls.point(self.viewport, e.pos):
                return True
            self.controls.press("button", e.button, down)
        elif e.type == pg.MOUSEWHEEL and e.y:
            if self.bridge.wide and not self.aim and self.viewport.target(pg.mouse.get_pos()) is None:
                return True
            button = 4 if e.y > 0 else 5
            self.controls.press("button", button, True)
            self.controls.press("button", button, False)
        return True

    def draw(self):
        if not self.frame:
            return
        pg = self.pg
        v = self.viewport
        frame = self.frame
        if frame.get_size() != (v.width, v.height):
            frame = pg.transform.smoothscale(frame, (v.width, v.height))
        self.screen.fill((0, 0, 0))
        self.screen.blit(frame, (v.left, v.top))
        pg.display.flip()

    def play_audio(self):
        # Maintain the output queue even during window resizes and 2160p decoding.
        stopped = self.bridge.stopped
        while not stopped.is_set():
            priming = not self.channel.get_busy()
            if len(self.bridge.samples) < (3 if priming else 1) or self.channel.get_queue() is not None:
                stopped.wait(0.003)
                continue
            block = self.bridge.samples.popleft()
            sound = self.pg.mixer.Sound(buffer=block)
            if not self.channel.get_busy():
                if self.chunks:
                    self.restarts += 1
                self.channel.play(sound)
            else:
                self.channel.queue(sound)
            self.chunks += 1

    def step(self):
        if not self.bridge.check():
            return False
        for event in self.pg.event.get():
            if not self.event(event):
                return False
        self.controls.tick()
        if self.bridge.images:
            frame = self.bridge.images.pop()
            if self.viewport.width <= frame.width // 2:
                # Request a smaller JPEG decoding pass for the windowed UHD view.
                from PIL import Image

                with Image.open(BytesIO(frame.jpeg), formats=["JPEG"]) as source:
                    require(source.size == (frame.width, frame.height), "Unexpected frame dimensions")
                    source.draft("RGB", (self.viewport.width, self.viewport.height))
                    surface = self.pg.image.frombytes(source.tobytes(), source.size, "RGB")
            else:
                surface = self.pg.image.load(BytesIO(frame.jpeg), "frame.jpg")
                require(surface.get_size() == (frame.width, frame.height), "Unexpected frame dimensions")
            self.frame = surface
            self.draw()
            self.count += 1
        elif not self.count and monotonic() - self.start > 12:
            raise RuntimeError("No frame from the private display")
        self.clock.tick(144)
        return True


def view(desk, uhd, volume, *, probe=0):
    if probe:
        os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    pg = sdl()
    require(0 <= volume <= 100, "Volume must be between 0 and 100")
    study = desk.artwork("status").startswith("Requested on")
    try:
        pg.display.init()
        pg.font.init()
        if volume:
            try:
                pg.mixer.init(frequency=RATE, size=-16, channels=CHANNELS, buffer=2048, allowedchanges=0)
            except pg.error as exc:
                print(f"Audio unavailable ({exc}). Continuing muted.", file=sys.stderr)
                volume = 0
        with Bridge(desk, audio=bool(volume), fps=24 if uhd else 60) as bridge:
            window = Window(pg, desk, bridge, uhd=uhd, study=study, volume=volume)
            while window.step():
                if probe and monotonic() - window.start >= probe:
                    break
            if probe:
                require(window.count > 0 and (not volume or window.chunks > 0), "Playback check failed")
                print(
                    f"Received {window.count} frames and submitted {window.chunks} stereo blocks "
                    f"in {monotonic() - window.start:.2f} seconds using dummy SDL devices."
                )
                if volume:
                    missing = max(0, bridge.received - window.chunks - len(bridge.samples))
                    print(
                        f"Audio blocks received {bridge.received}, pending {len(bridge.samples)}, "
                        f"dropped {missing}, idle restarts {window.restarts}."
                    )
            return window.count
    except pg.error as exc:
        raise RuntimeError(f"SDL failed ({exc})") from exc
    finally:
        pg.quit()
