"""Capital ship frames. Stations run aft from the stem, in decimetres."""

from .bora_heavy import Forge
from .sable import UNIT


def section(y, *side):
    """Mirror a deck-to-keel half section about the centerline."""
    return [(x, y, z) for x, z in side] + [(-x, y, z) for x, z in reversed(side)]


class Slipway(Forge):
    def __init__(self, fine, middle):
        super().__init__(fine, (middle, 0))

    def complete(self):
        """Keep the Forge's plate joints proportional, including modifier radii."""
        ratio = 0.1 / UNIT
        for body in self.bodies.values():
            body.points = [tuple(v * ratio for v in p) for p in body.points]
        self.bodies = {(g, f, r * ratio): b for (g, f, r), b in self.bodies.items()}
        return self

    def louvre(self, face, box, count, finish="Titanium", upright=True, fill=0.52, high=3.6):
        super().louvre(face, box, count, finish, upright, fill, high)
        # Keep broad highlights over the largest recesses at the LOD switch.
        if self.fine:
            return
        a, b, c, d = box
        width, length = face.lengths
        if max(width * (c - a), length * (d - b)) < 70:
            return
        bars = min(5, count)
        for i in range(bars):
            lo, hi = (i + 0.3) / bars, (i + 0.7) / bars
            if upright:
                strip = (a + lo * (c - a), b, a + hi * (c - a), d)
            else:
                strip = (a, b + lo * (d - b), c, b + hi * (d - b))
            self.tile(finish, face, strip, 0.6, high, 0)

    def ports(self, face, box, count, high=5):
        """A ribbon of light behind a dark glazed observation deck."""
        self.tile("Ink", face, box, 0, high, 0)
        self.tile("Glass", face, box, high - 0.2, high + 0.6, 0)
        a, b, c, d = box
        for i in range(count):
            u = a + (c - a) * (i + 0.18) / count
            w = (c - a) * 0.56 / count
            self.tile(
                "Drive",
                face,
                (u, b + (d - b) * 0.36, u + w, b + (d - b) * 0.64),
                high - 0.2,
                high + 0.25,
                0,
            )


def channels(paints):
    """Blender 3.3 glTF recognizes Separate Color for packed G/B channels."""
    for paint in paints.values():
        tree = paint.node_tree
        for old in [node for node in tree.nodes if node.type == "SEPRGB"]:
            new = tree.nodes.new("ShaderNodeSeparateColor")
            new.location = old.location
            tree.links.new(old.inputs[0].links[0].from_socket, new.inputs[0])
            for a, b in zip(old.outputs, new.outputs):
                for target in [link.to_socket for link in a.links]:
                    tree.links.new(b, target)
            tree.nodes.remove(old)
    drive = paints["Drive"].node_tree.nodes["Principled BSDF"]
    drive.inputs["Emission Strength"].default_value = 1.5
