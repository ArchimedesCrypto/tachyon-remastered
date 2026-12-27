"""E14 secondary equipment. Run python -m tools.studio.equip_extra to draw.
Add --retail to refresh the key header and private comparison sheet.
"""
import argparse
from io import BytesIO
from math import cos, sin, tau

from PIL import Image, ImageDraw, ImageColor

from . import equipment_icons as primary
from .equipment_icons import (
    ROOT, S, Panel, INK, DARK, STEEL, LIGHT, TEAL, OCHRE, COPPER,
    FIRE, LIME, UV, ICE, RED,
)

OUTPUT = ROOT / "assets/studies/equip_extra/r01"
HEADER = ROOT / "tools/glide/equip_extra_keys.h"
SHEET = ROOT / ".local/icons-preview/wave16g_equip_extra_compare.png"
SQUARE = "AFTRBRN CLOAKB LPIPB SCRAMB SMRTSLDB TARGB".split()
WIDE = """BLAST BLOSSM BURSTL CLOAK CLUSTERR CORONA CORONAM EMP EMPMENU EMPPOD
EXAFTERB GABLAST GAT GBLAST GFORTIS GHEAVYL GHELIOS GLIGHTL GMEDL GSECO GSHIELD
HEAVYL HELIOS HELOSMSL KEYSIG KYSIGSC LIGHTL LIMPM LPIP MEDL PLASMA RADDEC RAIL
REMMINE SARGGEN SCRAM SECO SGPOD SMARTG SMRTDF SMRTSLD STING TARG TRACWV""".split()
SIZES = {n: (32 if n in SQUARE else 64, 32) for n in sorted(SQUARE + WIDE)}
ALIASES = {"CORONAM": "CORONA", "EMPMENU": "EMPBURST"}
PEARL, GOLD, BRONZE = "#b5c5c7", "#c9aa66", "#91604b"


class Part(Panel):
    def hull(self, y, profile, paint=STEEL):
        """Turn a sequence of (station, radius) pairs under a strip light."""
        def band(top, bottom, color):
            points = [(round(x*S), round((y+r*top)*S)) for x, r in profile]
            points += [(round(x*S), round((y+r*bottom)*S)) for x, r in reversed(profile)]
            self.draw.polygon(points, color)

        band(-1, 1, INK)
        rgb = ImageColor.getrgb(paint)
        for i in range(-22, 22):
            t = i/24
            # Sky reflection, narrow highlight, shadow and bounce from below.
            value = .43 + .53*cos((t+.39)*3) + .42*max(0, t)
            shine = 95*max(0, 1-abs(t+.46)*6) + 46*max(0, 1-abs(t-.72)*10)
            band(t, (i+1)/24, tuple(min(255, round(c*value+shine)) for c in rgb))
        for x, r in (profile[0], profile[-1]):
            self.line((x, y-r, x, y+r), INK, .32)

    def collar(self, x, y, width, r, paint=STEEL):
        self.hull(y, [(x, r*.85), (x+.4, r), (x+width-.4, r), (x+width, r*.85)], paint)
        self.line((x+.5, y-r*.72, x+.5, y+r*.28), LIGHT, .25)

    def fins(self, x, y, span, sweep, chord, paint):
        for side in (-1, 1):
            tip = y+side*span
            self.plate((x, y, x+sweep, tip, x+sweep+chord, tip,
                        x+chord+4, y), paint)
            self.line((x+sweep+1, tip-side, x+sweep+chord-.5, tip-side), LIGHT, .45)

    def vents(self, x, y, count):
        for i in range(count):
            u = x+1.7*i
            self.line((u, y+1, u+.9, y-1), INK, .9)
            self.line((u+.5, y+1, u+1.4, y-1), LIGHT, .18)


# Each display retains its own bezel and the unused texture area to its right.
SCREENS = {"AFTRBRN": FIRE, "CLOAK": ICE, "LPIP": RED, "SMRTSLD": "#516fff",
           "TARG": RED, "SCRAM": "#8cbd29", "KEYSIG": LIME, "KYSIGSC": LIME}


def screen(name):
    small = name in SQUARE
    legend = name.removesuffix("B") if small else name
    color = "#97c633" if name == "CLOAKB" else SCREENS[legend]
    p = Part(SIZES[name][0], color)
    if name == "KEYSIG":
        for y in (5, 17, 21):
            p.tube(42, 51, y, 1.3)
        p.box(16, 0, 29, 27, STEEL)
        for y in (2, 14):
            p.box(24, y, 19, 11, DARK)
            for i in range(3):
                p.box(29, y+2+i*2.5, 11, 1.7, INK)
                p.bar(30, y+2.8+i*2.5, 31+i*2)
    w = 24 if small else 27
    c = w/2
    trim = (TEAL if legend in ("LPIP", "SMRTSLD") else BRONZE) if small else STEEL
    p.box(0, 0, w, w, DARK, 2)
    p.box(1, 1, w-2, w-2, trim, 2)
    p.box(c-9, 2, 18, w-4, INK)
    p.box(c-8, 3, 16, w-6, "#03140d", 2)
    for x in (2, w-2):
        for y in (3, w-3):
            p.core(x, y, 1)
        for i in range(5):
            p.line((x-1, c+2*i-4, x+1, c+2*i-4), INK, .9)
    for y in range(5, w-4):
        p.line((c-7, y, c+7, y), "#102b20", .35)

    def trace(points, ink=color, width=1):
        p.line([c+v for v in points], ink, width, True)

    def ring(r, start=0, length=64):
        trace([v for i in range(start, start+length+1)
               for v in (r*cos(i*tau/64), r*sin(i*tau/64))])

    if legend == "AFTRBRN":
        for x in (-3, 3):
            p.tube(c+x-2, c+x+2, c-3, 3)
            trace((x-1, 0, x, 6, x+1, 0), FIRE, 1.5)
            trace((x, 0, x, 3), "#fffeda")
    elif legend == "CLOAK":
        ring(6)
        for i in range(-4, 5):
            h = (17-i*i)**.5
            trace((i, -h, i, h), color, .8 if i <= 0 else .3)
    elif legend == "LPIP":
        trace((-6, -6, 6, -6), ICE)
        ring(4, 0, 24)
        ring(4, 32, 24)
        trace((-1, 0, 1, 0), FIRE, 2)
        trace((-5, 6, 5, 6), LIME, .6)
    elif legend == "SMRTSLD":
        trace((-6, -6, 6, -6, 5, 3, 0, 7, -5, 3, -6, -6), color, 1.7)
        trace((4, -5, -1, 0, 1, 0, -4, 5), "#ffec42", 1.6)
    elif legend == "TARG":
        for i in range(4):
            ring(4.6, i*16+2, 12)
        trace((-6, 0, 6, 0))
        trace((0, -7, 0, 7))
        trace((-1, 0, 1, 0), "#fff2c8", .55)
    elif legend == "SCRAM":
        for y in (-4, 0, 4):
            trace((-6, y, -3, y, -2, y-2, 1, y+2, 2, y, 6, y), color, .75)
    else:
        for s in (-1, 1):
            trace((-6*s, -6, -3*s, -6, 3*s, 6, 6*s, 6))
            trace((-6*s, -2, -3*s, -2, 3*s, 2, 6*s, 2), FIRE, .7)
        ring(6, 4, 24)
        ring(6, 36, 24)
    return p


# Receiver end, centreline, receiver radius, overall length, barrel, livery, lamp.
GUNS = {
    "LIGHTL": (12, 5.5, 5.3, 57, 1.3, PEARL, FIRE),
    "MEDL": (25, 6.5, 6.3, 57, 1.8, BRONZE, FIRE),
    "HEAVYL": (15, 8, 6, 57, 2, BRONZE, RED),
    "GLIGHTL": (19, 5, 3, 46, 1.35, PEARL, ICE),
    "GMEDL": (23, 6.5, 4.5, 57, 1.6, PEARL, ICE),
    "GHEAVYL": (16, 6, 5.8, 57, 1.65, TEAL, ICE),
    "BURSTL": (24, 8, 7.9, 53, 2.1, BRONZE, FIRE),
    "GAT": (15, 8, 7.9, 47, 3.1, STEEL, RED),
    "PLASMA": (25, 6, 5.9, 57, 1.7, STEEL, UV),
    "RAIL": (23, 6, 5.9, 57, 2, GOLD, FIRE),
}


def gun(name):
    end, y, r, tip, bore, paint, color = GUNS[name]
    p = Part(64, color)
    for dy in ((-3, 3) if name == "BURSTL" else (0,)):
        v = y+dy
        p.tube(end-3, tip-.5, v, bore, PEARL)
        if name == "GAT":
            for j in (-2, 0, 2):
                p.tube(end-2, tip-.6, v+j, 1)
            for x in (18, 32, 43):
                p.collar(x, v, 3, 3.5)
        else:
            p.collar(end-1, v, 5 if name != "GMEDL" else 12, bore+.55, paint)
            p.bar(end+2, v, 47 if name == "HEAVYL" else tip-7, .55)
            p.collar(tip-6, v, 5, bore+.65, paint)
        p.bar(tip-1, v, tip-.3, bore*1.4)
    if name in ("HEAVYL", "GHEAVYL", "PLASMA"):
        reach = 25 if name == "PLASMA" else 32
        for s in (-1, 1):
            h = y+s*(y-1.1)
            p.plate((6, h-1, reach-4, h-1, reach, y, reach-2, y,
                     reach-5, h+1, 6, h+1), paint)
            p.bar(12, h, reach-6, .7)
        p.collar(reach-4, y, 3, y*.6, STEEL)
        if name == "HEAVYL":
            p.collar(48, y, 3, 6, DARK)
    if name == "PLASMA":
        p.core(15, y, 4.5)
        end = 10
    if name == "RAIL":
        p.hull(y, [(47, 2), (50, 5), (57, 1)], STEEL)
    p.hull(y, [(0, r*.65), (3, r), (end-4, r), (end, r*.62)], paint)
    p.collar(1, y, 2.6, r*.9)
    if name in ("BURSTL", "RAIL", "MEDL"):
        for x in (5, 8, 11):
            p.collar(x, y, 2.5, r, GOLD if name == "RAIL" else STEEL)
    elif end > 13:
        p.vents(5, y, (end-8)//2)
    p.core(end-4, y, min(3.1, r*.68))
    return p


def projectile(name):
    p = Part(64, ICE)
    if name in ("GBLAST", "GABLAST"):
        p.hull(8, [(0, 5), (5, 8), (30, 8), (38, 5), (52, 3), (57, .5)], TEAL)
        p.hull(8, [(1, 4), (5, 5), (28, 5), (43, 2), (54, .2)], PEARL)
        for y in (1.6, 14.4):
            p.tube(1, 30, y, 1.5, PEARL)
        if name == "GABLAST":
            p.hull(8, [(1, 1), (34, 2), (51, 0)], TEAL)
            p.bar(5, 8, 46)
        else:
            p.vents(5, 8, 7)
            p.bar(22, 8, 32)
    elif name == "BLAST":
        p.color = FIRE
        p.hull(8, [(0, 2), (4, 8), (17, 6), (39, 6), (45, 3)], STEEL)
        for x in range(18, 37, 5):
            p.collar(x, 8, 4, 6.5, GOLD)
            p.bar(x+1, 8, x+3, 9)
        p.hull(8, [(40, 2), (45, 7), (48, 7), (57, .5)], PEARL)
        p.collar(42, 8, 2, 4, COPPER)
    elif name in ("GHELIOS", "HELOSMSL"):
        p.color = "#ffda57"
        p.fins(33, 8, 8, 4, 5, GOLD)
        p.hull(8, [(0, 4), (5, 5), (36, 6.5), (48, 5), (54, 1.8)], TEAL)
        p.hull(8, [(0, 3.8), (32, 5.4), (38, 2), (45, .6)], PEARL)
        p.collar(45, 8, 2, 5.5, GOLD)
        p.vents(4, 8, 5)
        p.bar(30, 8, 43)
        p.bar(52, 8, 53.5, 3)
    elif name == "CLUSTERR":
        for y in (3, 7, 11):
            p.tube(35, 57, y, 2.2)
            p.bar(55, y, 56.5, 2.6)
        p.hull(7, [(0, .5), (9, 5), (20, 7), (51, 7), (53, 5)], PEARL)
        p.collar(47, 7, 3, 7, STEEL)
        p.vents(23, 7, 6)
        p.bar(36, 7, 45)
    elif name == "HELIOS":
        p.color = FIRE
        for y in (4, 8, 12):
            p.tube(12, 54, y, 2, BRONZE)
            p.bar(50, y, 53, 1.3)
        p.hull(8, [(0, 8), (6, 7), (14, 3)], GOLD)
        p.collar(18, 8, 22, 6, BRONZE)
        p.collar(37, 8, 3, 6, GOLD)
        p.hazard(21, 8, 5)
    elif name == "GSHIELD":
        p.color = LIME
        p.hull(7, [(0, 3), (21, 7), (48, 7), (55, 5), (57, 1)], PEARL)
        p.hull(7, [(1, 1), (17, 2), (56, 2)], DARK)
        for x in range(4, 54, 5):
            p.bar(x, 7, x+2, 1.5)
        for y in (2, 12):
            p.bar(26, y, 43)
    elif name in ("EMPPOD", "GFORTIS", "BLOSSM"):
        p.color = {"EMPPOD": ICE, "GFORTIS": LIME, "BLOSSM": UV}[name]
        y = {"EMPPOD": 8, "GFORTIS": 7.5, "BLOSSM": 6.5}[name]
        if name == "GFORTIS":
            p.tube(34, 57, y, .9)
            p.hull(y, [(0, 3), (18, y), (32, y), (48, 1)], TEAL)
            p.core(28, y, 6.5)
            p.bar(5, y, 39, 1.1)
        elif name == "EMPPOD":
            p.hull(y, [(0, 2), (9, 8), (18, 8), (36, 5), (47, .5)], TEAL)
            p.tube(0, 21, y, 1.6, PEARL)
            p.core(25, y, 7.7)
            p.bar(32, y, 41)
        else:
            for v in (3, 10):
                p.tube(0, 24, v, 1.8, TEAL)
            p.hull(y, [(6, 1), (15, y), (24, y), (31, 2)], TEAL)
            p.collar(26, y, 12, 4.6, PEARL)
            p.hull(y, [(37, 4), (40, 6), (47, 1)], STEEL)
            p.core(41, y, 3)
            p.bar(7, y, 23)
    elif name == "EMP":
        p.color = UV
        p.fins(15, 9.5, 9.4, 28, 9, STEEL)
        p.tube(14, 54, 9.5, 1)
        p.hull(9.5, [(0, .5), (7, 7.5), (14, 7), (21, 4)], "#484780")
        p.collar(10, 9.5, 3, 7.4)
        p.bar(17, 9.5, 47)
        p.core(6, 9.5, 3)
    elif name == "GSECO":
        p.color = LIME
        p.fins(25, 8, 8, 5, 3, TEAL)
        p.hull(8, [(0, 2), (4, 8), (12, 8), (18, 3), (29, 5), (57, .5)], PEARL)
        p.collar(19, 8, 7, 5)
        p.core(28, 8, 4)
        p.bar(35, 8, 48)
    elif name == "SECO":
        p.color = LIME
        p.fins(9, 8, 6, -9, 7, BRONZE)
        p.collar(33, 8, 15, 5, BRONZE)
        p.hull(8, [(5, 3), (14, 8), (32, 8), (39, 4)], STEEL)
        p.tube(9, 35, 8, 2, DARK)
        p.bar(14, 8, 31)
    elif name == "STING":
        p.fins(9, 8, 8, -8, 7, PEARL)
        p.hull(8, [(0, 3), (7, 5), (26, 4), (39, .5)], TEAL)
        p.collar(22, 8, 3, 4.6)
        p.bar(9, 8, 20)
    elif name == "TRACWV":
        p.color = "#ffe683"
        p.hull(5, [(0, 2), (11, 4.8), (20, 5), (25, .6)], TEAL)
        p.bar(6, 5, 19, 1.2)
        p.core(19, 5, 5)
    else:
        raise KeyError(name)
    return p


DEVICES = {"CORONA": FIRE, "EXAFTERB": ICE, "LIMPM": RED, "RADDEC": FIRE,
           "REMMINE": RED, "SARGGEN": UV, "SGPOD": LIME, "SMARTG": ICE, "SMRTDF": LIME}


def device(name):
    p = Part(64, DEVICES[name])
    if name == "EXAFTERB":
        for y in (3.5, 19.5):
            p.line((16, y, 31, y, 42, 11.5), DARK, 2)
            p.line((16, y-.6, 31, y-.6, 42, 10.9), LIGHT, .5)
            p.tube(0, 27, y, 3.5)
            for x in range(2, 25, 5):
                p.collar(x, y, 2.4, 3.5)
        p.tube(0, 45, 11.5, 3.5)
        p.hazard(8, 11.5, 6)
        p.hull(11.5, [(34, 3), (43, 5), (58, 11), (61, 11)], STEEL)
        p.collar(40, 11.5, 4, 6, COPPER)
        p.bar(59, 11.5, 60.5, 17)
    elif name in ("CORONA", "SMRTDF"):
        for s in (-1, 1):
            def wing(points, paint):
                p.plate([v for x, y in points for v in (22.5+s*x, y)], paint)

            if name == "CORONA":
                wing([(5, 6), (12, 9), (22, 16), (16, 15), (5, 12)], GOLD)
            else:
                wing([(5, 6), (20, 6), (22, 3), (20, 12), (8, 15)], STEEL)
                p.bar(22.5+s*17, 8, 22.5+s*11)
        paint = GOLD if name == "CORONA" else STEEL
        p.hull(8, [(12, 2), (16, 7), (22, 8), (29, 7), (33, 2)], paint)
        for x in (15, 27):
            p.box(x, 6, 3, 9, paint)
        p.core(22.5, 8, 5.5)
    elif name == "LIMPM":
        for s in (-1, 1):
            for v in (-1, 1):
                p.plate((28+s*3, 11, 28+s*4, 11+v*11, 28+s*14, 11+v*10,
                         28+s*9, 11+v*7, 28+s*24, 11+v*2), PEARL)
            p.core(28+s*8, 11, 5.5)
        p.tube(0, 57, 11, 1.1)
        p.collar(26, 11, 4, 7, STEEL)
    elif name == "SARGGEN":
        p.fins(18, 9.5, 9.5, -5, 3, PEARL)
        p.fins(29, 9.5, 9.5, 7, 4, TEAL)
        p.hull(9.5, [(0, .2), (13, 6), (38, 7), (55, .2)], PEARL)
        for x in (12, 18, 33, 39):
            p.collar(x, 9.5, 3, 7, STEEL)
        p.core(27, 9.5, 6)
        p.bar(40, 9.5, 48)
    elif name == "RADDEC":
        for y in (4, 8, 12):
            p.tube(0, 27, y, 1)
        p.hull(8, [(4, 3), (9, 8), (18, 8), (23, 3)], BRONZE)
        p.collar(10, 8, 6, 8, STEEL)
        p.core(13, 8, 4)
    elif name == "REMMINE":
        for s in (-1, 1):
            p.plate((18, 8, 23, 8+s*8, 41, 8+s*8, 29, 8+s*6, 26, 8), STEEL)
        p.tube(0, 41, 8, 1.4)
        p.collar(0, 8, 24, 5, BRONZE)
        p.hazard(4, 8, 5)
        p.core(25, 8, 4.5)
    elif name == "SMARTG":
        p.tube(0, 42, 9.5, 1.7)
        p.fins(39, 9.5, 9.5, -7, 2, STEEL)
        p.hull(9.5, [(32, 1), (39, 5), (47, 2)], STEEL)
        p.core(41, 9.5, 3.5)
        p.bar(3, 9.5, 29, .55)
    elif name == "SGPOD":
        p.box(7, 0, 3, 16, PEARL)
        p.tube(0, 17, 8, 2.3, PEARL)
        p.core(8.5, 8, 5.5)
    return p


def render(name):
    name = ALIASES.get(name, name)
    if name == "EMPBURST":
        return primary.render(name)
    if name in SQUARE or name in SCREENS:
        return screen(name).finish()
    if name in GUNS:
        return gun(name).finish()
    if name in DEVICES:
        return device(name).finish()
    art = projectile(name).finish()
    if name == "HELOSMSL":
        # Same model as GHELIOS, translated five texels right and seven down.
        canvas = Image.new("RGBA", art.size)
        canvas.paste(art, (20, 28))
        return canvas
    return art


def retail():
    from tachyon.archive import Region, directory
    from tachyon.inventory import locate

    path = locate() / "TACHYON.PFF"
    sheet = Image.new("RGB", (5*536, 10*160), "#141d27")
    draw = ImageDraw.Draw(sheet)
    lines = [
        "// Generated by tools.studio.equip_extra --retail (ARGB1555, level zero).",
        "#pragma once", "#include <cstdint>", "", "namespace equip_extra_keys {",
        "struct Icon { const char* stem; unsigned width, height; std::uint64_t tag; };",
        "constexpr Icon icons[] = {",
    ]
    with path.open("rb") as stream:
        entries = directory(Region(stream, path.name, 0, path.stat().st_size))[1]

        def read(stem):
            entry = entries[stem + ".PCX"]
            return entry.read(0, entry.size)

        seen = {primary.draw_key(read("EMPBURST"), 64): "EMPBURST"}
        for i, (stem, (w, h)) in enumerate(SIZES.items()):
            raw = read(stem)
            tag = primary.draw_key(raw, w)
            if seen.get(tag) != ALIASES.get(stem):
                raise ValueError(f"Unexpected alias for {stem}")
            if stem in ALIASES:
                lines.append(f"    // {stem} shares the draw key and art of {ALIASES[stem]}.")
            seen.setdefault(tag, stem)
            lines.append(f'    {{"{stem}", {w}, {h}, 0x{tag:016x}ULL}},')
            x, y = i%5*536+6, i//5*160+4
            draw.text((x, y), f"{stem}   {w} x {h}    retail")
            draw.text((x+264, y), "r01")
            with Image.open(BytesIO(raw)) as pcx, Image.open(OUTPUT / f"{stem}.png") as art:
                pcx.info["transparency"] = 0
                ref = pcx.convert("RGBA").resize(art.size, Image.Resampling.NEAREST)
                sheet.paste(ref, (x, y+19), ref)
                sheet.paste(art, (x+264, y+19), art)
    lines.extend(["};", "} // namespace equip_extra_keys", ""])
    HEADER.write_text("\n".join(lines), encoding="ascii")
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(SHEET)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retail", action="store_true")
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for stem in SIZES:
        render(stem).save(OUTPUT / f"{stem}.png")
    if args.retail:
        retail()
