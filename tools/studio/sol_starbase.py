"""Build Sol and its review plates with python -m tools.studio.sol_starbase."""

from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import ocf_starbases_a as base  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402


class OpenDeck(Kit):
    """Keep complete castings outside the doorway, including overhead trusses."""

    def raw(self, finish, vertices, faces, bevel=0):
        x, y, z = np.asarray(vertices).T
        if x.min() > 32 and y.max() > -14 and y.min() < 23:
            if z.max() > -154 and z.min() < 144:
                return
        # Recess the port wall and its service ribs together for the taxi camera.
        if x.max() < -32 and y.max() > -14 and y.min() < 23:
            vertices = np.asarray(vertices) - [9, 0, 0]
        super().raw(finish, vertices, faces, bevel)


def flight_deck(kit):
    deck = OpenDeck(kit.fine)
    base.flight_deck(deck)
    for (_, finish, bevel), body in deck.bodies.items():
        kit.raw(finish, body.points, body.faces, bevel)

    # Hub coordinates. The runway slab ends at x=39. Carry the roof across
    # to a closed service gallery just inside the octagonal pressure hull.
    box = kit.box
    box("Ink", (42, 8, -224), (6, 50, 140))
    box("Ink", (42, 8, 145), (6, 50, 2))
    box("Ink", (42, 28, -5), (6, 10, 298))
    box("Deck", (76, -20.6, -5), (74, 4, 298))
    box("Ink", (76, 27, -5), (74, 6, 298))
    box("Wall", (114, 3, -5), (4, 46, 298))
    for z in (-152, 142):
        box("Wall", (76, 3, z), (74, 46, 4))
        box("Ink", (41, 4, z), (6, 42, 6))
        box("Brass", (37.8, 4, z), (0.6, 40, 4))
        box("Signal", (37.4, 4, z), (0.4, 27, 1))
    box("Ink", (39, 22, -5), (9, 6, 298))
    box("Slot", (34, 20, -5), (1, 1, 294))
    for i in range(7):
        z = -132 + i * 42
        box("Ink", (113, 3, z), (5, 43, 3))
        box("Drive", (111, 3, z), (1, 25, 0.6))
        box("Drive", (39, 18.8, z), (3, 0.6, 23))
        box("Ceramic", (74, -18.6, z), (60, 0.4, 0.6))
        if kit.fine:
            box("Ink", (75, 23, z), (61, 3, 2))
            for side in (-1, 1):
                for j in range(8):
                    box("Wall", (113, -10 + j * 3, z + side * 10), (3, 2.6, 14))
                box("Signal", (111, 15, z + side * 10), (1, 1, 13))


def render_plates(folder):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(folder / "source.blend"), use_scripts=False)
    with base.probe.retail() as entries:
        ref = base.probe.triangles(base.probe.assemble(entries, "SBASE_E.OCF"))
    base.probe.VIEWS.update(
        port=(-1, 0.3, 0.5), stern=(-0.4, 0.3, -1), keel=(0.7, -0.6, -1)
    )
    base.render(
        "sol_starbase",
        ref,
        "plate",
        ["front", "side", "top", "dock", "port", "stern", "keel"],
        1920,
        32,
    )


def plates(folder):
    from PIL import Image, ImageDraw, ImageFont
    from tools.studio.ocf_starbases_b import clean_review

    clean_review(folder / "review.png")

    # The bundled r01 packet directory has a strict four-file contract.
    def view(key):
        path = (
            folder / "review.png"
            if key == "hero"
            else base.PRIVATE / f"sol_starbase-plate-{key}.png"
        )
        with Image.open(path) as source:
            return Image.frombytes("RGB", source.size, source.tobytes())

    view("top").save(folder.parent / "plan.png")
    for name, views in (
        ("sheet", ("hero", "dock", "side", "top")),
        ("turnaround", ("front", "port", "stern", "keel")),
    ):
        image = Image.new("RGB", (3840, 2160))
        for index, key in enumerate(views):
            x, y = index % 2 * 1920, index // 2 * 1080
            image.paste(
                view(key).resize((1920, 1080), Image.Resampling.LANCZOS), (x, y)
            )
            ImageDraw.Draw(image).text(
                (x + 35, y + 26),
                key.upper(),
                font=ImageFont.load_default(size=32),
                fill="#90d8d5",
            )
        image.save(folder.parent / (name + ".png"))


if __name__ == "__main__":
    name = "sol_starbase"
    folder = base.library.location(
        base.library.specification(name), base.library.BUNDLED
    )
    if "bpy" in sys.modules:
        base.PRIVATE.mkdir(parents=True, exist_ok=True)
        if "--plates" not in sys.argv:
            with base.probe.retail() as entries:
                parts = base.probe.assemble(entries, "SBASE_E.OCF")
            base.create(name, parts)
            base.render(name, base.probe.triangles(parts), "study", ["hero"], 3840, 128)
            (base.PRIVATE / f"{name}-study-hero.png").replace(folder / "review.png")
        render_plates(folder)
    else:
        import subprocess
        from tools.studio import scrub

        subprocess.run(
            [
                scrub.blender_path(),
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                __file__,
                "--",
                *sys.argv[1:],
            ],
            check=True,
        )
        if "--plates" not in sys.argv:
            scrub.clean(folder / "source.blend")
        plates(folder)
