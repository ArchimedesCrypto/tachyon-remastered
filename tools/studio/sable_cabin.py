"""Sable 18 courier cabin. Render with Blender in factory-startup background mode."""

from math import cos, pi, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.cabin import (
    area,
    block,
    collection,
    disk,
    fastener,
    finish,
    mirror,
    plate,
    render,
    studio,
    text,
    tube,
)


def lamps(x, y, d, count, spacing, colour="Warm"):
    plate("Diode socket", "Seal", x - 1, y - 0.91, (count - 1) * spacing + 3.5, 3.15, d, 0.7, 0.23)
    for i in range(count):
        plate("Inspection LED", colour, x + i * spacing, y, 1.5, 1.36, d - 0.0016, 0.42, 0.17, 0.66)


def latch(x, y, d):
    plate("Service latch", "Ink", x, y, 13, 6.2, d, 1.63, 0.41)
    plate("Latch bar", "Edge", x + 1, y + 1, 11, 4.1, d - 0.002, 0.72, 0.3)
    plate("Inset catch", "Seal", x + 3, y + 1.2, 6.8, 1.7, d - 0.0035)
    plate("Catch paint", "Gold", x + 3.4, y + 3.84, 6.2, 0.87, d - 0.0038, 0.26, 0.1)


def roof():
    collection("01  |  Canopy pressure seal")
    for s in (-1, 1):
        outline = [(-31, -44), (329, -42), (329, 36), (268, 34), (226, 24), (108, 17), (61, 10), (-31, 8)]
        block("Canopy hood", "Seal", mirror(outline, s), 1.56, 14, 2.5)
        outline = [(-21, -24), (326, -24), (326, 31), (262, 30), (216, 19), (118, 15), (75, 8), (-21, 6)]
        block("Upper extrusion", "Edge", mirror(outline, s), 1.501, 10, 1.48)
        outline = [(38, -10), (225, -10), (225, 17), (120, 12), (68, 6), (39, 5)]
        block("Sun strip", "Oxide", mirror(outline, s), 1.452, 8, 0.92)
        tube(
            "Seal lip",
            "Rubber",
            mirror([(-16, 3), (81, 8), (116, 14), (214, 18), (259, 28), (281, 31)], s),
            1.12,
            1.406,
        )
        tube(
            "Lock bar",
            "Edge",
            mirror([(124, -8), (163, 9), (221, 13), (235, 18), (255, 18)], s),
            1.67,
            1.376,
        )
        tube("Marker", "Warm", mirror([(176, 8.9), (213, 11.04)], s), 0.45, 1.37)
        for x, y in [(114, 5), (165, 6), (221, 8)]:
            fastener(x if s < 0 else 640 - x, y, 1.363, 1.26)
    collection("02  |  Visor latches")
    block(
        "Central sun visor",
        "Ink",
        [
            (212, -24),
            (428, -24),
            (425, 12),
            (410, 22),
            (366, 28),
            (355, 37),
            (285, 37),
            (274, 28),
            (230, 22),
            (215, 12),
        ],
        1.322,
        14,
        1.46,
    )
    block(
        "Cast overhead rib",
        "Ochre",
        [
            (219, -16),
            (421, -16),
            (418, 10),
            (405, 19),
            (363, 24),
            (353, 32),
            (287, 32),
            (277, 24),
            (235, 19),
            (222, 10),
        ],
        1.289,
        9,
        1.25,
    )
    plate("Release housing", "Rubber", 277, -18, 86, 46, 1.268, 8, 1.4, 8)
    plate("Release casting", "Edge", 280, -16, 80, 41.6, 1.261, 6, 1.15, 6)
    plate("Lock and serial", "Ink", 283, -14, 74, 36.4, 1.249, 4, 0.82, 5)
    plate("Release channel", "Seal", 290, 3.1, 60, 7.97, 1.239, 2, 0.62)
    plate("Catch", "Brass", 293, 4.9, 54, 4.3, 1.234, 1.27, 0.45)
    for x in [296, 344]:
        fastener(x, 7.13, 1.224, 1.23)
    text("SABLE   /   18", 320, 16.39, 1.226, 5.35)
    for s in (-1, 1):
        x = 233 if s < 0 else 365
        plate("Ventilator", "Seal", x, -10, 42, 22.1, 1.257, 3, 0.9, 4)
        for j in range(8):
            plate("Air guide", "Edge", x + 2.45 + j * 4.83, -8, 1.78, 18.6, 1.253, 0.59, 0.29)
        for j in range(3):
            x1 = 242 + j * 8.79
            tube("Keep clear", "Ink", mirror([(x1, 14.3), (x1 + 5.1, 19.55)], s), 0.9, 1.231)
        x2 = 290 if s < 0 else 350
        fastener(x2, 16.6, 1.219, 1.19)


def shell():
    collection("03  |  Lower dash and vibration mounts")
    rail = [
        (-25, 347),
        (27, 328),
        (151, 328),
        (185, 324),
        (285, 324),
        (299, 319),
        (341, 319),
        (355, 324),
        (455, 324),
        (489, 328),
        (613, 328),
        (665, 347),
    ]
    block("Instrument hood", "Rubber", rail + [(678, 541), (-44, 541)], 1.369, 23, 2.2)
    tube("Heel seal", "Seal", rail, 1.31, 1.338)
    plate("Forward dash rail", "Ink", -15, 336, 670, 165, 1.326, 15, 3.17, 16)
    plate("Instrument bed", "Blue steel", -23, 347, 686, 159, 1.307, 17, 1.8, 14)
    for side in (-1, 1):
        profile = [
            (-23, 345),
            (28, 331),
            (147, 331),
            (168, 328),
            (279, 328),
            (286, 337),
            (268, 344),
            (125, 345),
            (31, 346),
            (-22, 361),
        ]
        block("Suspension shelf", "Edge", mirror(profile, side), 1.288, 11, 1.17)
        tube(
            "Cable raceway",
            "Ink",
            mirror([(-12, 347), (30, 333.5), (134, 333.5), (163, 330.1), (268, 330.1)], side),
            1.12,
            1.261,
        )
        tube("Top light strip", "Warm", mirror([(34, 333.5), (106, 333.5)], side), 0.39, 1.246)
        x = 22.3 if side < 0 else 554
        plate("Corner trim", "Ochre", x, 335.29, 64.4, 7.1, 1.241, 1.56, 0.6, 4)
        for j in range(2):
            fastener(x + 3.99 + j * 56.24, 338.83, 1.227, 1.205)
        for j in range(5):
            xx = x + 10.22 + j * 9.81
            plate("Slotted rail", "Seal", xx, 337.79, 7.45, 1.92, 1.224, 0.54, 0.165)
        tube(
            "Woven cable", "Brass", mirror([(-9, 480), (24, 472), (96, 472), (123, 481)], side), 1.79, 1.056
        )
        tube(
            "Cable return",
            "Ink",
            mirror([(-9, 485), (24, 476.35), (96, 476.35), (123, 485)], side),
            1.83,
            1.053,
        )
        tube("Instrument light", "Cold", mirror([(150, 332), (196, 332)], side), 0.41, 1.228)
        x1 = 221 if side < 0 else 368
        lamps(x1, 331.69, 1.223, 6, 2.85, "Warm" if side < 0 else "Cold")
        latch(198 if side < 0 else 429, 329.05, 1.207)
        x2 = 241 if side < 0 else 390
        for i in range(4):
            plate("Link", "Edge", x2 + i * 2.7, 329.72, 1.44, 5.26, 1.217, 0.53, 0.26)
    plate("Scope top", "Oxide", 284, 321.76, 72, 21, 1.187, 7.7, 0.82, 5)
    plate("Reflex hood", "Ink", 288, 322.38, 64, 18, 1.178, 4, 0.83, 5)
    plate("Reflex bed", "Seal", 293, 325.36, 54, 6.55, 1.173, 2.3, 0.52, 3)
    for i in range(17):
        plate("Anti-glare fins", "Blue steel", 295.83 + i * 2.91, 325.81, 1.87, 5.48, 1.167, 0.56, 0.21, 2)
    for x in (290, 350):
        fastener(x, 330.5, 1.157, 1.28)


def pod(label, x, y, w, h, d, alloy="Ochre", radius=7):
    collection("04  |  Detachable instruments")
    plate(label + " damper", "Seal", x - 5, y - 6, w + 10, h + 12, d + 0.041, radius + 3, 1.43, 11)
    plate(label + " case", alloy, x - 3.83, y - 4.7, w + 7.66, h + 9.4, d + 0.032, radius + 1, 1.26, 9)
    plate(
        label + " front ring",
        "Edge",
        x - 2.98,
        y - 3.26,
        w + 5.96,
        h + 6.52,
        d + 0.024,
        radius + 0.6,
        0.93,
        7,
    )
    plate(label + " rubber", "Rubber", x - 2.18, y - 2.55, w + 4.36, h + 5.1, d + 0.016, radius, 0.77, 6)
    plate(label + " bevel", "Ink", x - 1.39, y - 1.59, w + 2.78, h + 3.18, d + 0.009, radius, 0.54, 5)
    plate(label + " screen", "Smoke", x, y, w, h, d, radius, 0.62, 3)
    for i in (-1, 1):
        for j in (-1, 1):
            fastener(
                x + w / 2 + i * (w / 2 - radius * 0.2),
                y + h / 2 + j * (h / 2 - radius * 0.21),
                d - 0.006,
                1.11,
            )
    for i in range(2):
        plate("Corner tab", "Brass", x + (w - 16) * (i + 0.02), y - 3.64, 14, 1.83, d - 0.008, 0.79, 0.24)
    plate("Corner mark", "Cold", x + 17.61, y - 2.95, 5.1, 0.83, d - 0.009, 0.28, 0.135)


def consoles():
    # All instrument readings, warning lamps and target names are drawn by the live pilot display.
    pod("Distribution", 7, 348.1, 129.3, 118, 1.166, "Brass")
    pod("Reactor", 142.25, 338.6, 135.1, 127.7, 1.119, "Ink", 9.6)
    pod("Integrity", 283, 338, 104, 128.1, 1.073, "Ochre")
    pod("Emitters", 393, 338.6, 129.73, 127.6, 1.108, "Ink", 8)
    pod("Target", 529.2, 345, 109, 121, 1.158, "Brass", 8)
    collection("05  |  Scopes and service switches")
    for i in range(2):
        # Flush bezels behind the two dynamic scopes.
        x, y, w, h = (211.6, 408.9, 65.55, 45.8) if i == 0 else (335.1, 402.3, 50.5, 30)
        d = 1.113 if i == 0 else 1.063
        guide = [(x + w * cos(pi * j / 48), y + h * sin(pi * j / 48)) for j in range(96)]
        block("Scope well", "Well", guide, d, 2, 0.8)
        tube("Scope lip", "Blue steel", [*guide, guide[0]], 0.676, d - 0.003)
        for j in range(8):
            a = pi * (j + 0.5) / 4
            x1, y1 = x + w * cos(a), y + h * sin(a)
            x2, y2 = x + (w - 3.13) * cos(a), y + (h - 2.87) * sin(a)
            tube("Sector marker", "Cerulean", [(x1, y1), (x2, y2)], 0.27, d - 0.005)
    for x in [139.4, 279.94, 390.29, 525.86]:
        plate("Lozenge", "Blue steel", x - 1.27, 355.27, 2.56, 92.1, 1.023, 1.1, 0.44, 4)
        for j in range(2):
            plate("Friction block", "Rubber", x - 1.22, 362.8 + j * 67.8, 2.39, 10.04, 1.018, 0.95, 0.2)
            plate("Friction stripe", "Warm", x - 0.48, 365.4 + j * 67.8, 0.96, 3.26, 1.011, 0.29, 0.1)
    plate("Lower bar", "Ink", 105, 470, 430, 28, 1.016, 7, 1.5, 8)
    for s in (-1, 1):
        x = 130 if s < 0 else 418
        plate("Service label", "Seal", x, 471.51, 92, 12.4, 1.007, 3.37, 0.64, 5)
        plate("Service label inner", "Blue steel", x + 1.7, 472.96, 88.6, 9.3, 1.003, 2.35, 0.52, 3)
        text("DISTRIBUTION" if s < 0 else "PAYLOAD", x + 46, 476.7, 0.998, 3.83)
        for i in [0.088, 0.912]:
            fastener(x + 92 * i, 476.7, 0.992, 1.17)
        x = 227.89 if s < 0 else 371
        latch(x, 473.56, 0.999)
        lamps(x + 18, 476, 0.998, 6, 3.12, "Warm" if s < 0 else "Cold")
    plate("Emergency bus", "Rubber", 274.5, 470.2, 91, 21, 1.001, 5, 1.03, 10)
    plate("Isolator", "Rescue", 280, 473.5, 80, 14, 0.989, 4, 0.69, 8)
    plate("Isolator face", "Ink", 287, 475, 66, 9, 0.985, 2, 0.58, 4)
    text("PUSH  /  PULL", 320, 478, 0.972, 3.12)
    for x in [283.77, 356.11]:
        disk("Retaining pin", "Brass", x, 478, 1.69, 0.971)
    for x in [112, 527]:
        fastener(x, 475, 1.002, 2.15)


def assemble():
    finish("Ochre", (0.61, 0.246, 0.03), 0.47, 0.39, 514)
    finish("Oxide", (0.233, 0.075, 0.019), 0.73, 0.37, 410)
    finish("Brass", (0.378, 0.216, 0.075), 0.842, 0.327, 495)
    finish("Rubber", (0.009, 0.011, 0.016), 0.07, 0.585, 728)
    finish("Smoke", (0.003, 0.011, 0.017), 0.29, 0.46, 0, 0.069)
    roof()
    shell()
    consoles()
    studio("Sable 18")
    area(
        "Warm deck light", (1, 0.454, 0.138), (0.09, 0.06, -0.734), (-0.09, -0.2, -1.13), 0.87, 0.397, 0.065
    )


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :], builder=assemble)
