"""Offline menu checks. Run python -m tools.glide.ui_audit [--rects] [--font-dir DIR]."""

import argparse
from collections import defaultdict
import inspect
from itertools import product
from pathlib import Path
import re

from . import typeface

ROOT = Path(__file__).resolve().parent
THEMES = ("Green", "Amber", "Violet")
SHEETS = {"job_board.h": 3, "map_keys.h": 4, "terminal_keys.h": 24, "frontend_keys.h": 15}
SOURCES = (
    *SHEETS,
    "deck.h",
    "keychart.h",
    "station.h",
    "terminal.h",
    "glyphs.h",
    "layout.h",
    "instruments.h",
    "rooms.cpp",
    "map_ui.cpp",
    "job_board.cpp",
    "terminal_screens.cpp",
    "frontend_screens.cpp",
    "lettering.cpp",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sources():
    return {name: (ROOT / name).read_text(encoding="utf-8") for name in SOURCES}


def array(src, name):
    match = re.search(r"\b" + name + r"\[\]\s*=\s*\{(.*?)\n\};", src, re.S)
    require(match, f"Missing table {name}")
    return match[1]


def numbers(s):
    return tuple(map(float, s.split(",")))


def edges(x, y, w, h):
    return x, y, x + w, y + h


def rooms(src):
    deck = src["deck.h"]
    layouts = re.findall(r'\{"(\w+)",\d+,(\w+),', array(deck, "layouts"))
    require(len(layouts) == 8, "Expected eight room layouts")
    for name, table in layouts:
        entries = array(deck, table)
        keys = re.findall(r"\{\{([^}]+)\},\d+,\d+,(\d+),\{([^}]+)\}", entries)
        require(13 <= len(keys) == entries.count("{{"), f"Incomplete room {name}")
        for index, (rect, phases, tags) in enumerate(keys):
            hashes = re.findall(r"0x([0-9a-fA-F]+)ULL", tags)
            require(len(hashes) == int(phases), f"{name} phase count")
            if index < 6:
                x, y = index % 3 * 256, index // 3 * 256
                require(
                    numbers(rect) == (x, y, min(256, 640 - x), min(256, 480 - y)) and len(hashes) == 1,
                    f"{name} wall {index}",
                )
            yield name, index, edges(*numbers(rect)), int(hashes[0], 16)


def signatures(src):
    pages = defaultdict(list)
    for name, index, _, key in rooms(src):
        if index < 6:
            pages[name].append(key)
    for file, count in SHEETS.items():
        table = array(src[file], "sheets")
        rows = re.findall(r"\{(?:navigation::)?(\w+),\s*\{\s*// (\w+\.PCX)\s+([^}]+)\}\}", table)
        require(len(rows) == count == table.count(".PCX"), f"Incomplete sheets in {file}")
        if file != "frontend_keys.h":
            expected = [theme for theme in THEMES for _ in range(max(1, count // 3))]
            if file == "map_keys.h":
                expected.append("Violet")
            require([row[0] for row in rows] == expected, f"Theme order in {file}")
        for _, name, body in rows:
            pages[name].extend(int(h, 16) for h in re.findall(r"0x([0-9a-fA-F]+)ULL", body))
    require(len(pages) == 54, "Missing or duplicate screen")
    owners = defaultdict(list)
    for name, tags in pages.items():
        require(len(tags) == 6 and all(tags), f"Incomplete tiles for {name}")
        for i, key in enumerate(tags):
            owners[key].append((name, i))
    for key, uses in owners.items():
        if len(uses) > 1:
            # The two centre cells are shared artwork. Tile zero selects the page.
            require(
                any(uses == [("MULTI2.PCX", i), ("MP_IPX.PCX", i)] for i in (1, 4)),
                f"Tile collision {key:#x} at {uses}",
            )
    return dict(pages)


def project(box, width):
    left, t, r, b = box
    require(0 <= left < r <= 640 and 0 <= t < b <= 480, f"Invalid logical rectangle {box}")
    require(width in (2880, 3840), "Unknown output")
    pad = (width - 2880) // 2
    return pad + 4.5 * left, 4.5 * t, pad + 4.5 * r, 4.5 * b


# Known artwork that runs under an edge. Match the original bounds before
# intersecting with the viewport so new overflow never passes by clipping.
BLEED = {
    (514, 423, 654, 452),
    (24, -20, 310.5, 200.5),
    (-16, 39, 160, 323),
    (480, 39, 656, 323),
    (-16, 334, 460, 458),
    (-2, 335, 142, 457),
    (355, 103, 654, 126),
    (352, 345, 655, 464),
    (-12, 214, 145, 354),
    (-12, 354, 363, 431),
    (372, 199, 649, 363),
    (312, 44, 657, 212),
    (-18, 134, 371, 418),
    (-10, -4, 153, 88),
    (553, 37, 641, 96),
    (562, 31, 659, 73),
    *((-12, y, 41, y + 25) for y in range(48, 340, 31)),
    *((-18, y, 9, y + 25) for y in range(43, 340, 31)),
}


def visible(box):
    if box in BLEED:
        left, t, r, b = box
        return max(left, 0), max(t, 0), min(r, 640), min(b, 480)
    return box


def coordinate(expr, values):
    """Only the numeric, variable-offset and two-way forms used by the painters."""
    if "?" in expr:
        condition, options = expr.split("?")
        expr = options.split(":")[0 if values[condition.strip()] else 1].strip()
    if expr in values:
        return values[expr]
    match = re.fullmatch(r"(\w+)([+-]\d+)", expr)
    if match:
        return values[match[1]] + int(match[2])
    return float(expr)


def painted(file, source):
    # Track enclosing for blocks and same-line range loops. Ignore the helper
    # implementations that simply forward their l,t,r,b parameters.
    scope = ""
    loops = []
    for raw in source.splitlines():
        line = raw.partition("//")[0].strip()
        if fun := re.match(r"void (\w+)\(", line):
            scope = fun[1]
            loops = []
        if line == "}" and loops and loops[-1][0] == len(raw) - len(raw.lstrip()):
            loops.pop()
        local = {}
        for var, nums in re.findall(r"for \(int (\w+):\{([\d,]+)\}\)", line):
            local[var] = numbers(nums)
        for var, lo, op, hi, step in re.findall(
            r"for \(int (\w+)=(\d+);\1(<=?)(\d+);\1\+=(\d+)\)", line
        ):
            local[var] = range(int(lo), int(hi) + (op == "<="), int(step))
        if local and line.endswith("{"):
            loops.append((len(raw) - len(raw.lstrip()), local))
            continue
        if scope in ("panel", "tab", "rail", "recess"):
            continue
        for kind, args in re.findall(r"\b(panel|tab|rail|recess|slab|glowFrame)\(([^)]*)\)", line):
            fields = [s.strip() for s in args.split(",")[: 3 if kind == "rail" else 4]]
            axes = {k: v for _, loop in loops for k, v in loop.items()} | local
            for field in fields:
                if "?" in field:
                    axes[field.split("?")[0].strip()] = (True, False)
            if scope == "settings" and fields[0] == "x":
                axes["x"] = numbers(re.search(r"deathmatch \? (\d+ : \d+)", source)[1].replace(":", ","))
            if scope == "casino" and fields[0] == "left-1":
                axes["face"] = (True, False)
            for combination in product(*axes.values()):
                env = dict(zip(axes, combination))
                if "face" in env:
                    for var in ("y", "left"):
                        a, b = re.search(rf"int {var}=.*?face \? (\d+) : (\d+)", source).groups()
                        val = int(a if env["face"] else b)
                        env[var] = val if var == "y" else env["x"] - val
                box = tuple(coordinate(field, env) for field in fields)
                if kind == "rail":
                    x, top, bottom = box
                    box = x, top, x + 13.5, bottom
                if env.get("side"):
                    left, t, r, b = box
                    box = 640 - r, t, 640 - left, b
                yield f"{file}/{scope}/{kind}", box


def rectangles(src):
    controls = ("Hangar", "Transit", "File", "Options", "News", "Chart", "Board")
    for room, i, rect, _ in rooms(src):
        if 6 <= i < 13:
            yield f"{room}/{controls[i - 6]}", rect
    deck = src["deck.h"]
    right, left, w, h = map(
        int, re.search(r"b.at\(mirrored \? (\d+) : (\d+),b.top,(\d+),(\d+)\)", deck).groups()
    )
    for x in (left, right):
        for y in map(int, re.findall(r"b.top!=(\d+)", deck)):
            yield "directory", edges(x, y, w, h)
    for group, body in re.findall(r"constexpr Pane (\w+)\[\]=\{(.*?)\n\};", src["rooms.cpp"], re.S):
        for name, points in re.findall(r"\{deck::(\w+),\{(.+?)\}\},", body):
            vertices = [numbers(pair) for pair in re.findall(r"\{([^}]+)\}", points)]
            require(len(vertices) == 4, f"Malformed {group}/{name}")
            x, y = zip(*vertices)
            yield f"{group}/{name}", (min(x), min(y), max(x), max(y))
    for file in ("map_keys.h", "job_board.h"):
        for coords in re.findall(r"b\.at\(([\d,]+)\)", src[file]):
            yield file, edges(*numbers(coords))
    for fn in ("row", "position"):
        body = re.search(rf"\b{fn}\(const Rect& b\) \{{(.*?)\n\}}", src["job_board.h"], re.S)[1]
        x, w, h = map(int, re.findall(r"b\.\w+!=(\d+)", body))
        for top in re.findall(r"b.top==(\d+)", body):
            yield fn, edges(x, int(top), w, h)
    for x, end, y, bottom in re.findall(
        r"v.ax>=(\d+) && v.ax<=(\d+) && v.ay>=(\d+) && v.by<=(\d+)", src["job_board.h"]
    ):
        yield "thumb", (int(x), int(y), int(end) + 1, int(bottom))
    for coords in re.findall(r"\btile\(([-\d,]+)\)", src["frontend_screens.cpp"]):
        yield "frontend fill", edges(*numbers(coords))
    for name in ("tab", "body", "exitTab", "exitBody"):
        for coords in re.findall(r"\{([\d,]+)\}", array(src["keychart.h"], name)):
            yield name, edges(*numbers(coords))
    for file, count in (
        ("map_ui.cpp", 3),
        ("job_board.cpp", 8),
        ("terminal_screens.cpp", 62),
        ("frontend_screens.cpp", 62),
    ):
        boxes = list(painted(file, src[file]))
        require(len(boxes) == count, f"Review parsed panes in {file}")
        yield from boxes


def geometry(src):
    layout = re.sub(r"\s+", "", src["layout.h"])
    for expr in ("s=2160.0/480", "{wide?480:0,0,2880,2160}", "{safe().x+s*x,s*y}"):
        require(expr in layout, "Safe projection changed")
    # Origins are dynamic for terminal pills. Check the acceptance constraints
    # separately from the fixed board/map instances in the coordinate inventory.
    buttons = re.sub(r"\s+", "", src["terminal_screens.cpp"])
    for guard in (
        "panel.read(v,c,150./255,654)",
        "b.width==208&&b.right()<=640",
        "b.height!=29||(!primary&&(b.width!=140||b.right()<640))",
    ):
        require(guard in buttons, "Review terminal button limits")
    require(
        "px[j]>=-margin&&px[j]<=rightLimit+margin&&py[j]>=-margin&&py[j]<=480+margin"
        in re.sub(r"\s+", "", src["instruments.h"]),
        "Panel clipping changed",
    )
    result = []
    for name, raw in rectangles(src):
        box = visible(raw)
        small, wide = (project(box, width) for width in (2880, 3840))
        left, t, r, b = small
        require(
            0 <= left < r <= 2880 and 0 <= t < b <= 2160 and wide == (left + 480, t, r + 480, b),
            f"Unsafe projection of {name}",
        )
        result.append((name, raw, box, small, wide))
    require(len(result) == 56 + 4 + 44 + 12 + 6 + 2 + 3 + 30 + 135, "Review rectangle coverage")
    return result


def contrast(rgb1, rgb2):
    def luminance(rgb):
        return sum(
            w * (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
            for w, c in zip((0.2126, 0.7152, 0.0722), rgb)
        )

    lo, hi = sorted(map(luminance, (rgb1, rgb2)))
    return (hi + 0.05) / (lo + 0.05)


def palettes(src):
    station, terminal, lettering = src["station.h"], src["terminal.h"], src["lettering.cpp"]

    def paint(spec):
        if not spec.startswith("{"):
            spec = re.search(rf"\b{spec}(\{{[^}}]+\}})", station)[1]
        rgb = []
        for value in spec[1:-1].split(","):
            a, _, b = value.partition("/")
            rgb.append(float(a) / float(b or 1))
        require(len(rgb) == 3 and all(0 <= c <= 1 for c in rgb), f"Invalid paint {spec}")
        return rgb

    def colors(source, name):
        body = re.search(rf"\b{name}\{{(.*?)\}};", source, re.S)[1]
        return map(paint, re.findall(r"\{[^}]+\}|\w+", body))

    def check(label, bed, normal, hot):
        ratios = contrast(bed, normal), contrast(bed, hot)
        require(min(ratios) >= 4.5, f"{label} text contrast below 4.5: {ratios}")
        return ratios

    results = {}
    for room in ("vegas", "dispatch", "quarantine"):
        bed, _, ink, hot = colors(station, room + "RoomPalette")
        results[room + " room"] = check(room, bed, ink, hot)
    green = [
        paint(re.search(pattern, lettering)[1])
        for pattern in (
            r"box.top==240 \? Paint\{[^}]+\} : Paint(\{[^}]+\})",
            r"return (\{[^}]+\});\s*\}\s*(?:double snap\(|void letter\()",
        )
    ]
    weight = float(re.search(r"mix\(station::white,tube.hot,([\d.]+)\)", lettering)[1])
    for theme, room in zip(THEMES, ("green", "bora", "span")):
        bed, _, ink, hot = colors(station, room + "RoomPalette")
        results[theme + " room"] = check(theme, bed, ink, hot)
        line, _, hot, field, edge = colors(terminal, theme.lower() + "Tube")
        normals = (
            green
            if theme == "Green"
            else [[a * (1 - weight) + b * weight for a, b in zip(paint("white"), hot)]]
        )
        weights = re.search(
            r"mix\(p.field,p.line,theme==navigation::Amber \? ([\d.]+) : ([\d.]+)",
            src["terminal_screens.cpp"],
        )
        blend = float(weights[1 if theme == "Amber" else 2])
        center = [a * (1 - blend) + b * blend for a, b in zip(field, line)]
        pairs = [check(theme, bg, normal, hot) for bg in (edge, field, center) for normal in normals]
        results[theme + " terminal"] = tuple(map(min, zip(*pairs)))
    return results


def atlas(src, font_dir=None):
    lettering = re.sub(r"\s+", "", src["lettering.cpp"])
    for fragment in (
        "code<32||code>126",
        "id==32",
        "GL_ALPHA8,1024,512",
        "64*(id%16)+m[0]-1",
        "64*(id/16)+m[1]-1",
        "64*(id%16)+m[2]+1",
        "64*(id/16)+m[3]+1",
    ):
        require(fragment in lettering, f"Review atlas sampling at {fragment}")
    require(typeface.CELL == 64, "Atlas stride mismatch")
    generator = re.sub(r"\s+", "", inspect.getsource(typeface.rasterize))
    for guard in (
        "range(128)",
        "33<=code<=126",
        "CELL*16,CELL*8",
        "min(ink[:2])<2",
        "max(ink[2:])>CELL-2",
        "ifnotink",
    ):
        require(guard in generator, f"Review font generator at {guard}")
    chars = set()
    for name in ("stationPages", "chartPages", "offerPages"):
        strings = re.findall(r'"([^"]*)"', array(src["glyphs.h"], name))
        require(strings, f"Missing glyph mappings for {name}")
        chars.update("".join(strings))
    chars.update("".join(re.findall(r'"([^"]+)"', src["rooms.cpp"].split("namespace rooms")[1])))
    require(all(32 <= ord(c) <= 126 for c in chars), "Unsupported station character")
    if font_dir is None:
        return None
    image, bounds = typeface.rasterize(typeface.FACE.read(font_dir, False))
    return padding(image.size, bounds)


def padding(size, bounds):
    require(size == (1024, 512) and len(bounds) == 128 and not any(bounds[32]), "Invalid atlas or space")
    margins = []
    for code in range(33, 127):
        left, t, r, b = bounds[code]
        require(2 <= left < r <= 62 and 2 <= t < b <= 62, f"Unsafe glyph {code}")
        margins.append(min(left, t, 64 - r, 64 - b))
    return min(margins)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font-dir", type=Path, help="directory with the pinned Barlow font")
    parser.add_argument("--rects", action="store_true", help="list projected edges")
    args = parser.parse_args()
    src = sources()
    pages = signatures(src)
    unique = len({tag for tags in pages.values() for tag in tags})
    print(f"{len(pages)} screens, {unique} unique tiles, {6 * len(pages) - unique} shared, 0 collisions")
    rows = geometry(src)
    print(f"{len(rows)} visible rectangles, {sum(r != b for _, r, b, *_ in rows)} clipped draws")
    if args.rects:
        print("source | logical | 2880 | 3840")
        for source, raw, *boxes in rows:
            print(source, *(",".join(f"{n:g}" for n in box) for box in boxes), sep=" | ")
    for label, (normal, hot) in palettes(src).items():
        print(f"{label}: normal {normal:.2f}, hot {hot:.2f}")
    cache = typeface.CACHE if (typeface.CACHE / typeface.FACE.name).is_file() else None
    margin = atlas(src, args.font_dir or cache)
    print(
        "ASCII 32-126 sampling OK.",
        f"Minimum padding {margin}px."
        if margin
        else "Ink unmeasured. Supply --font-dir to check glyph pixels.",
    )


if __name__ == "__main__":
    main()
