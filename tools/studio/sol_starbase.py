"""Build Sol with its starboard taxiway using factory-startup Blender -P.

After export, run in the project Python environment from the repository root:
    python -m tools.studio.scrub clean assets/studies/sol_starbase/r01/source.blend
    python -c "from tools.studio.ocf_starbases_b import clean_review; clean_review('assets/studies/sol_starbase/r01/review.png')"
"""

from pathlib import Path
import sys
from unittest.mock import patch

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


original_deck = base.flight_deck


def flight_deck(kit):
    deck = OpenDeck(kit.fine)
    original_deck(deck)
    for (_, finish, bevel), body in deck.bodies.items():
        kit.raw(finish, body.points, body.faces, bevel)

    # Hub coordinates. The runway slab ends at x=39. Carry the roof across
    # to a closed service gallery just inside the octagonal pressure hull.
    box = kit.box
    box("Ink", (42, 8, -224), (6, 50, 140))
    box("Ink", (42, 8, 145), (6, 50, 2))
    box("Ink", (42, 28, -5), (6, 10, 298))
    box("Deck", (76, -20.6, -5), (74, 4, 298))
    box("Titanium", (76, 27, -5), (74, 6, 298))
    box("Ink", (114, 3, -5), (4, 46, 298))
    for z in (-152, 142):
        box("Ink", (76, 3, z), (74, 46, 4))
        box("Titanium", (41, 4, z), (6, 42, 6))
        box("Brass", (37.8, 4, z), (0.6, 40, 4))
        box("Signal", (37.4, 4, z), (0.4, 27, 1))
    box("Titanium", (39, 22, -5), (9, 6, 298))
    box("Brass", (34, 20, -5), (1, 1, 294))
    for i in range(7):
        z = -132 + i * 42
        box("Titanium", (113, 3, z), (5, 43, 3))
        box("Drive", (111, 3, z), (1, 25, 0.6))
        box("Drive", (39, 18.8, z), (3, 0.6, 23))
        box("Brass", (74, -18.6, z), (60, 0.4, 0.6))
        if kit.fine:
            box("Titanium", (75, 23, z), (61, 3, 2))
            for side in (-1, 1):
                for j in range(8):
                    box("Deck", (113, -10 + j * 3, z + side * 10), (3, 2.6, 14))
                box("Signal", (111, 15, z + side * 10), (1, 1, 13))


if __name__ == "__main__":
    name = "sol_starbase"
    with base.probe.retail() as entries:
        parts = base.probe.assemble(entries, "SBASE_E.OCF")
    with patch.object(base, "flight_deck", flight_deck):
        base.create(name, parts)
    base.PRIVATE.mkdir(parents=True, exist_ok=True)
    base.render(name, base.probe.triangles(parts), "study", ["hero"], 3840, 128)
    folder = base.library.location(
        base.library.specification(name), base.library.BUNDLED
    )
    (base.PRIVATE / f"{name}-study-hero.png").replace(folder / "review.png")
