"""Draw the logo and the pictures of the getting-started page as SVG files.

The pictures are drawn by code so that the blocks line up and the text in
them stays correct. Change something here, then run:

    uv run python scripts/make_docs_pictures.py
"""

from __future__ import annotations

import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "docs" / "assets" / "images"
SANS = 'font-family="Helvetica Neue, Helvetica, Arial, sans-serif"'
ROUND = 'font-family="Nunito, Arial Rounded MT Bold, Helvetica Neue, Helvetica, Arial, sans-serif"'
MONO = 'font-family="Menlo, Consolas, DejaVu Sans Mono, monospace"'
NAVY = "#14264f"
ORANGE = "#f47a14"
BLUE = "#1668c9"
GREEN = "#2f7d23"
RUST = "#c2470a"

# Each kind of block: top, left side, right side.
KINDS = {
    "grass": ("#8fd64a", "#a5653a", "#86502c"),
    "dirt": ("#a5653a", "#a5653a", "#86502c"),
    "stone": ("#b3b7bd", "#969aa1", "#7a7e85"),
    "path": ("#f3dc97", "#a5653a", "#86502c"),
    "gold": ("#ffe07a", "#f6b93b", "#dd9a22"),
    "leaves": ("#6fc65a", "#449c3d", "#347f31"),
    "wood": ("#b98b5a", "#8b5e3c", "#6f4a2e"),
    "cloud": ("#ffffff", "#e6f3ff", "#d3e8fb"),
}
FRINGE = ("#6fbb3a", "#5aa02f")      # the grass that hangs over the sides of a grass block


def mix(colour: str, amount: float) -> str:
    """Lighter (amount > 0) or darker (amount < 0) version of a #rrggbb colour."""

    target = 255 if amount > 0 else 0
    amount = abs(amount)
    parts = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(part + (target - part) * amount):02x}" for part in parts)


def points(pairs) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pairs)


def polygon(pairs, fill: str, stroke: str = "none", width: float = 0, extra: str = "") -> str:
    return (f'<polygon points="{points(pairs)}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{width}" stroke-linejoin="round" {extra}/>')


def text(x: float, y: float, words: str, size: float = 16, fill: str = NAVY, anchor: str = "middle",
         weight: str = "normal", font: str = SANS, extra: str = "") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}" {font} {extra}>{words}</text>')


def heading(x: float, y: float, words: str, size: float, fill: str = NAVY, anchor: str = "middle") -> str:
    """Big round letters with a white edge, so they read on any background."""

    return text(x, y, words, size, fill, anchor, "900", ROUND,
                f'stroke="#fff" stroke-width="{size * 0.16:.1f}" paint-order="stroke" stroke-linejoin="round"')


def badge(x: float, y: float, number: int, radius: float = 13, colour: str = ORANGE) -> str:
    return (f'<circle cx="{x:.1f}" cy="{y + 2:.1f}" r="{radius + 1.5}" fill="#00000030"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{colour}" stroke="#fff" stroke-width="{radius * 0.2:.1f}"/>'
            + text(x, y + radius * 0.38, str(number), size=radius * 1.2, fill="#fff", weight="900", font=ROUND))


def rounded(x, y, width, height, radius, fill, extra: str = "") -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" rx="{radius}" fill="{fill}" {extra}/>'


def pill(x: float, y: float, number: int, words: str) -> str:
    """A numbered label: an orange number and a few words."""

    width = 46 + len(words) * 9.6
    return (f'<g filter="url(#small)">{rounded(x - 15, y - 15, width, 30, 15, "#fff")}</g>'
            + badge(x, y, number, radius=14) + text(x + 22, y + 6, words, size=17, weight="900", anchor="start", font=ROUND))


def big_arrow(x: float, y: float, length: float = 46, back: bool = False) -> str:
    """A chunky orange arrow that starts at x and points right (or left)."""

    shape = [(0, -9), (length - 20, -9), (length - 20, -20), (length, 0), (length - 20, 20), (length - 20, 9), (0, 9)]
    sign = -1 if back else 1
    start = x + length if back else x
    pairs = [(start + sign * px, y + py) for px, py in shape]
    return f'<g filter="url(#small)">{polygon(pairs, ORANGE, "#fff", 2.5)}</g>'


class Blocks:
    """A small 3D scene made of boxes. x goes right-down, y goes left-down, z goes up."""

    def __init__(self, origin_x: float, origin_y: float, size: float, detail: int = 4) -> None:
        self.ox, self.oy, self.a, self.detail = origin_x, origin_y, size, detail
        self.edge = 0.22          # how dark the lines between sides are
        self.hang = (1, 1, 2)     # how far the grass may hang over a side, in texture squares
        self.items: list[tuple[float, str]] = []

    def at(self, x: float, y: float, z: float = 0) -> tuple[float, float]:
        return (self.ox + (x - y) * self.a, self.oy + (x + y) * self.a / 2 - z * self.a)

    def face(self, origin, across, down, colour: str, key: str, fringe: str | None = None, speckle: float = 0.09) -> str:
        """One side of a box with a pixel texture, like a Minecraft block."""

        def spot(i: float, j: float) -> tuple[float, float]:
            return self.at(*(origin[n] + across[n] * i + down[n] * j for n in range(3)))

        svg = polygon([spot(0, 0), spot(1, 0), spot(1, 1), spot(0, 1)], colour, mix(colour, -self.edge), 0.7)
        if not speckle and not fringe:
            return svg
        columns = max(1, round(max(abs(n) for n in across) * self.detail))
        rows = max(1, round(max(abs(n) for n in down) * self.detail))
        chance = random.Random(key)
        for i in range(columns):
            hang = chance.choice(self.hang) if fringe else 0
            for j in range(rows):
                roll = chance.random()
                if j < hang:
                    tone = mix(fringe, 0.12 if roll < 0.3 else 0)
                elif roll < 0.20 and speckle:
                    tone = mix(colour, -speckle)
                elif roll < 0.36 and speckle:
                    tone = mix(colour, speckle)
                else:
                    continue
                cell = [spot(i / columns, j / rows), spot((i + 1) / columns, j / rows),
                        spot((i + 1) / columns, (j + 1) / rows), spot(i / columns, (j + 1) / rows)]
                svg += polygon(cell, tone)
        return svg

    def box(self, x, y, z, dx, dy, dz, colours, key: str = "", order: float | None = None, fringe: bool = False,
            show=(True, True, True), speckle: float = 0.09) -> None:
        """A box. show = (top, left side, right side)."""

        name = key or f"{x},{y},{z}"
        svg = ""
        if show[1]:
            svg += self.face((x, y + dy, z + dz), (dx, 0, 0), (0, 0, -dz), colours[1], name + "l", FRINGE[0] if fringe else None, speckle)
        if show[2]:
            svg += self.face((x + dx, y + dy, z + dz), (0, -dy, 0), (0, 0, -dz), colours[2], name + "r", FRINGE[1] if fringe else None, speckle)
        if show[0]:
            svg += self.face((x, y, z + dz), (dx, 0, 0), (0, dy, 0), colours[0], name + "t", None, speckle)
        self.items.append((x + y + z if order is None else order, svg))

    def flat(self, svg: str, order: float) -> None:
        self.items.append((order, svg))

    def on_left(self, x: float, y: float, z: float) -> str:
        """A transform for drawing flat on a side that faces left. 1 unit is one block; down is +."""

        px, py = self.at(x, y, z)
        return f'transform="matrix({self.a},{self.a / 2},0,{self.a},{px:.1f},{py:.1f})"'

    def on_top(self, x: float, y: float, z: float) -> str:
        """A transform for drawing flat on a top. Letters run toward the upper right."""

        px, py = self.at(x, y, z)
        return f'transform="matrix({self.a},{-self.a / 2},{self.a},{self.a / 2},{px:.1f},{py:.1f})"'

    def island(self, tiles, kinds: dict | None = None, deep: int = 3, name: str = "island", plants: int = 5, keep=()) -> None:
        """A floating island: grass on top, earth below, rock at the bottom, narrower the deeper it goes."""

        tiles = set(tiles)
        kinds = kinds or {}
        chance = random.Random(name)
        depth = {}
        for (x, y) in tiles:
            rim = 0
            while rim < deep and all((x + i, y + j) in tiles for i in range(-rim - 1, rim + 2) for j in range(-rim - 1, rim + 2)):
                rim += 1
            depth[(x, y)] = 1 + min(deep, rim * 2 + chance.choice((0, 0, 1)))
        for (x, y) in sorted(tiles):
            kind = kinds.get((x, y), "grass")
            for z in range(-depth[(x, y)], 0):
                is_top = z == -1
                left_open = z < -depth.get((x, y + 1), 0)
                right_open = z < -depth.get((x + 1, y), 0)
                if not (is_top or left_open or right_open):
                    continue
                block = kind if is_top else ("dirt" if z >= -2 or (z == -3 and chance.random() < 0.4) else "stone")
                self.box(x, y, z, 1, 1, 1, KINDS[block], fringe=block == "grass" and is_top, show=(is_top, left_open, right_open))
        free = [tile for tile in sorted(tiles) if kinds.get(tile, "grass") == "grass" and tile not in set(keep)]
        chance.shuffle(free)
        flowers = ("#ff8fc0", "#ffffff", "#ffd23f")
        for index, (x, y) in enumerate(free[:plants]):
            if index % 3 == 2:
                self.flower(x + chance.uniform(-0.2, 0.2), y + chance.uniform(-0.2, 0.2), 0, chance.choice(flowers))
            else:
                self.tuft(x + chance.uniform(0.1, 0.5), y + chance.uniform(0.1, 0.5), 0, chance)
        # A few crumbs floating next to the island.
        far_x, far_y = max(x for x, _ in tiles), max(y for _, y in tiles)
        for cx, cy, cz, size in ((far_x + 1.5, far_y - 0.6, -2.6, 0.42), (-0.9, far_y + 0.9, -2.2, 0.34)):
            self.box(cx, cy, cz, size, size, size, KINDS["grass"], key=f"{name}{cx}", fringe=True, order=cx + cy + cz)

    def tuft(self, x: float, y: float, z: float, chance: random.Random) -> None:
        greens = ("#7fd044", "#5fb334", "#4b9a2b")
        for index in range(4):
            bx, by = x + chance.uniform(0, 0.3), y + chance.uniform(0, 0.3)
            self.box(bx, by, z, 0.07, 0.07, chance.uniform(0.18, 0.42), (greens[0], greens[1], greens[2]),
                     key=f"tuft{x}{y}{index}", order=bx + by + z + 0.5, speckle=0)

    def flower(self, x: float, y: float, z: float, colour: str) -> None:
        for dx, dy, tall in ((0.30, 0.34, 0.30), (0.52, 0.50, 0.22), (0.40, 0.62, 0.26)):
            bx, by = x + dx, y + dy
            self.box(bx + 0.05, by + 0.05, z, 0.06, 0.06, tall, ("#4f9433", "#3f7d29", "#356b22"), order=bx + by + z + 0.50, speckle=0)
            self.box(bx, by, z + tall, 0.17, 0.17, 0.13, (mix(colour, 0.3), colour, mix(colour, -0.15)), order=bx + by + z + 0.51, speckle=0)

    def tree(self, x: float, y: float, z: float = 0, tall: float = 1.4, wide: float = 1.7) -> None:
        middle = 0.5 - wide / 2
        self.box(x + 0.3, y + 0.3, z, 0.4, 0.4, tall, KINDS["wood"], order=x + y + z + 0.6)
        self.box(x + middle, y + middle, z + tall - 0.2, wide, wide, 0.8, KINDS["leaves"], order=x + y + z + 1.6, speckle=0.14)
        self.box(x + middle + 0.35, y + middle + 0.35, z + tall + 0.6, wide - 0.7, wide - 0.7, 0.6, KINDS["leaves"], order=x + y + z + 1.7, speckle=0.14)

    def player(self, x: float, y: float, z: float = 0, scale: float = 1.0, facing: str = "left") -> None:
        """A blocky player whose feet are in the middle of the tile at x, y."""

        order = x + y + z + 0.7
        shirt = ("#3fd0c9", "#16b3ad", "#0f8f8a")
        trousers = ("#5a67c4", "#3a48b0", "#2c3890")
        skin = ("#f6cfa6", "#f2c298", "#dba878")
        hair = "#5b3a26"
        turned = facing == "right"

        def spot(px: float, py: float, pz: float) -> tuple[float, float]:
            ux, uy = 0.5 + (px - 0.5) * scale, 0.5 + (py - 0.5) * scale
            if turned:
                ux, uy = uy, ux
            return self.at(x + ux, y + uy, z + pz * scale)

        def part(px, py, pz, dx, dy, dz, colours, index) -> None:
            ux, uy = 0.5 + (px - 0.5) * scale, 0.5 + (py - 0.5) * scale
            wx, wy = dx * scale, dy * scale
            if turned:
                ux, uy, wx, wy = uy, ux, wy, wx
                colours = (colours[0], colours[2], colours[1])
            self.box(x + ux, y + uy, z + pz * scale, wx, wy, dz * scale, colours, order=order + index * 0.001, speckle=0)

        parts = [
            (0.30, 0.40, 0.00, 0.19, 0.20, 0.42, trousers), (0.51, 0.40, 0.00, 0.19, 0.20, 0.42, trousers),
            (0.15, 0.40, 0.46, 0.14, 0.20, 0.42, (shirt[0], skin[1], skin[2])),
            (0.28, 0.38, 0.42, 0.44, 0.24, 0.46, shirt),
            (0.71, 0.40, 0.46, 0.14, 0.20, 0.42, (shirt[0], skin[1], skin[2])),
            (0.24, 0.26, 0.88, 0.52, 0.48, 0.50, (hair, skin[1], skin[2])),
        ]
        for index, values in enumerate(parts):
            part(*values, index)

        def front(x0, x1, z0, z1, fill) -> str:      # a patch on the face the player looks out of
            return polygon([spot(x0, 0.74, z1), spot(x1, 0.74, z1), spot(x1, 0.74, z0), spot(x0, 0.74, z0)], fill)

        def side(y0, y1, z0, z1, fill) -> str:       # a patch on the other side of the head
            return polygon([spot(0.76, y1, z1), spot(0.76, y0, z1), spot(0.76, y0, z0), spot(0.76, y1, z0)], fill)

        face = (front(0.24, 0.76, 1.25, 1.38, hair) + front(0.24, 0.33, 1.14, 1.25, hair) + front(0.67, 0.76, 1.14, 1.25, hair)
                + side(0.26, 0.74, 1.16, 1.38, mix(hair, -0.15))
                + front(0.34, 0.46, 1.08, 1.18, "#fff") + front(0.40, 0.46, 1.08, 1.18, "#27325e")
                + front(0.54, 0.66, 1.08, 1.18, "#fff") + front(0.54, 0.60, 1.08, 1.18, "#27325e")
                + front(0.44, 0.56, 0.96, 1.00, "#b56a4e"))
        self.flat(face, order + 0.01)

    def svg(self) -> str:
        return "".join(svg for _, svg in sorted(self.items, key=lambda item: item[0]))


def blob(width: int, depth: int, cut=()) -> set[tuple[int, int]]:
    """The tiles of an island: a rectangle without some corner tiles."""

    return {(x, y) for x in range(width) for y in range(depth)} - set(cut)


def cloud(x: float, y: float, size: float = 22) -> str:
    scene = Blocks(x, y, size)
    scene.edge = 0.04
    for bx, by, bz, dx, dy, dz in ((0, 0, 0, 3.2, 1.2, 0.8), (0.7, -0.1, 0.8, 1.6, 1.1, 0.7), (2.2, 0.3, 0.5, 1.6, 1.0, 0.7)):
        scene.box(bx, by, bz, dx, dy, dz, KINDS["cloud"], speckle=0)
    return f'<g opacity=".93">{scene.svg()}</g>'


def hills(width: int, base: float, seed: str) -> str:
    """Far-away block hills, pale in the haze."""

    chance = random.Random(seed)
    svg = ""
    for colour, step, low, high in (("#bfe6dc", 26, 20, 95), ("#a9dcc0", 22, 10, 60)):
        x, tall = -10.0, chance.uniform(low, high)
        while x < width + 10:
            tall = max(low, min(high, tall + chance.choice((-1, 0, 0, 1)) * step * 0.6))
            dip = 0.25 + 0.75 * abs((x / width) * 2 - 1) ** 1.3          # lower in the middle, so the scene stays clear
            svg += f'<rect x="{x:.0f}" y="{base - tall * dip:.0f}" width="{step + 1}" height="{tall * dip + 80:.0f}" fill="{colour}"/>'
            x += step
    return f'<g opacity=".55">{svg}</g>'


def frame(width: int, height: int, title: str, description: str, body: str, name: str, horizon: float = 0.62) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-labelledby="{name}-title {name}-desc">'
        f'<title id="{name}-title">{title}</title><desc id="{name}-desc">{description}</desc>'
        '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fcdf7"/>'
        '<stop offset=".55" stop-color="#b9e6fb"/><stop offset="1" stop-color="#e6f6fd"/></linearGradient>'
        '<radialGradient id="warm"><stop offset="0" stop-color="#fff3c4" stop-opacity=".95"/>'
        '<stop offset="1" stop-color="#fff3c4" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="shade"><stop offset="0" stop-color="#1c3b57" stop-opacity=".22"/>'
        '<stop offset="1" stop-color="#1c3b57" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="door" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffbe0"/>'
        '<stop offset="1" stop-color="#ffd45e"/></linearGradient>'
        '<filter id="soft" x="-20%" y="-20%" width="140%" height="150%">'
        '<feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#14264f" flood-opacity=".28"/></filter>'
        '<filter id="small" x="-20%" y="-30%" width="140%" height="180%">'
        '<feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#14264f" flood-opacity=".28"/></filter>'
        f'<marker id="tip" markerUnits="userSpaceOnUse" markerWidth="20" markerHeight="20" refX="12" refY="10" orient="auto">'
        f'<path d="M1,1 L19,10 L1,19 z" fill="{ORANGE}" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></marker>'
        f'<clipPath id="edge"><rect width="{width}" height="{height}" rx="26"/></clipPath></defs>'
        f'<g clip-path="url(#edge)"><rect width="{width}" height="{height}" fill="url(#sky)"/>'
        f'<circle cx="40" cy="{height * 0.42:.0f}" r="{height * 0.75:.0f}" fill="url(#warm)"/>'
        f'{hills(width, height * horizon, name)}'
        f'<rect y="{height * horizon + 40:.0f}" width="{width}" height="{height}" fill="#e6f6fd" opacity=".55"/>'
        f'{body}</g></svg>\n'
    )


def kw(word: str) -> str:
    return f'<tspan fill="#6fb2ff">{word}</tspan>'


def string(word: str) -> str:
    return f'<tspan fill="#c8f08a">{word}</tspan>'


def number(word: str) -> str:
    return f'<tspan fill="#ffc94d">{word}</tspan>'


def code_window(x: float, y: float, width: float, title: str, lines: list[tuple[int | None, str]], line_height: float = 36) -> str:
    """An editor window. Each line is (badge number or None, coloured SVG text)."""

    height = 46 + len(lines) * line_height + 22
    svg = (f'<g filter="url(#soft)">{rounded(x - 5, y - 5, width + 10, height + 10, 20, "#7f93cf")}'
           f'{rounded(x, y, width, height, 16, "#14224a")}</g>')
    svg += f'<path d="M{x},{y + 42} v-26 a16,16 0 0 1 16,-16 h{width - 32} a16,16 0 0 1 16,16 v26 z" fill="#263a73"/>'
    for index, colour in enumerate(("#ff6159", "#ffbd2e", "#28c941")):
        svg += f'<circle cx="{x + 26 + index * 24}" cy="{y + 21}" r="7.5" fill="{colour}"/>'
    svg += text(x + width / 2, y + 28, title, size=18, fill="#fff", font=MONO, weight="bold")
    for index, (number_, line) in enumerate(lines):
        base = y + 46 + (index + 1) * line_height - 8
        if number_ is not None:
            svg += badge(x + 32, base - 7, number_, radius=13.5)
        svg += f'<text x="{x + 60}" y="{base}" font-size="20" fill="#f3f6ff" xml:space="preserve" {MONO}>{line}</text>'
    return svg


def prompt_cube(scene: Blocks, colours=None, size: float = 1.0) -> str:
    """One block with a white code prompt on its sides: the logo."""

    scene.box(0, 0, -size, size, size, size, colours or KINDS["grass"], key="logo", fringe=colours is None)
    at = scene.at
    chevron = points([at(0.24 * size, size, -0.44 * size), at(0.60 * size, size, -0.62 * size), at(0.24 * size, size, -0.80 * size)])
    cursor = points([at(size, 0.74 * size, -0.80 * size), at(size, 0.28 * size, -0.80 * size)])
    width = scene.a * size * 0.17
    return (scene.svg()
            + f'<polyline points="{chevron}" fill="none" stroke="#fff" stroke-width="{width:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
            + f'<polyline points="{cursor}" fill="none" stroke="#fff" stroke-width="{width:.1f}" stroke-linecap="round"/>')


# ---------------------------------------------------------------------------
def logo() -> str:
    scene = Blocks(32, 5, 27)
    scene.hang = (1,)             # an even grass edge, so nothing runs into the prompt sign
    outline = points([scene.at(0, 0), scene.at(1, 0), scene.at(1, 0, -1), scene.at(1, 1, -1), scene.at(0, 1, -1), scene.at(0, 1)])
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64"><title>Minecraft Remote</title>'
            + f'<polygon points="{outline}" fill="#fff" stroke="#fff" stroke-width="6" stroke-linejoin="round"/>'
            + prompt_cube(scene)
            + f'<polygon points="{outline}" fill="none" stroke="#14264f" stroke-width="2.2" stroke-linejoin="round"/></svg>\n')


def hello_code_world() -> str:
    """A program on the left, and what the player does with it on the right."""

    body = cloud(120, 70) + cloud(1010, 52, 18) + cloud(560, 118, 14) + cloud(1090, 470, 16) + cloud(40, 540, 20)
    body += heading(600, 76, "Move your player with Python", 58)
    lines = [
        (None, f'{kw("from")} minecraft_remote.easy {kw("import")} mc'),
        (None, ""),
        (1, f'mc.walk_forward({number("3")})'),
        (2, "mc.turn_right()"),
        (3, f'mc.walk_forward({number("2")})'),
        (4, f'mc.chat({string("&quot;Hello!&quot;")})'),
    ]
    body += code_window(48, 150, 500, "hello.py", lines)
    body += heading(298, 480, "Python runs each line from top to bottom.", 22)

    scene = Blocks(890, 178, 48)
    tiles = blob(6, 6, cut=((0, 0), (5, 0), (0, 5), (5, 5), (5, 4)))
    route = [(1, 4), (1, 3), (1, 2), (1, 1), (2, 1), (3, 1)]
    body += '<ellipse cx="890" cy="578" rx="250" ry="20" fill="url(#shade)"/>'
    scene.island(tiles, {tile: "path" for tile in route}, deep=2, name="hello", plants=12, keep=route + [(0, 1), (0, 2), (4, 1), (2, 0), (3, 0)])
    scene.tree(0, 1, tall=1.5, wide=1.7)
    at = scene.at
    walk = [at(1.5, 4.25), at(1.5, 1.5), at(2.85, 1.5)]
    scene.flat(f'<polyline points="{points(walk)}" fill="none" stroke="{ORANGE}" stroke-width="5" stroke-dasharray="12 9" '
               f'stroke-linecap="round" stroke-linejoin="round" marker-end="url(#tip)"/>', 2.7)
    # The flag where the walk starts.
    scene.box(1.44, 4.55, 0, 0.1, 0.1, 1.0, KINDS["wood"], order=6.6, speckle=0)
    scene.flat(polygon([at(1.5, 4.55, 1.0), at(2.05, 4.55, 0.86), at(1.5, 4.55, 0.66)], "#e53935", "#b71c1c", 1), 6.61)
    scene.player(3, 1, scale=1.5, facing="right")
    body += scene.svg()
    one, two, three = at(1.5, 3.0), at(1.5, 1.5), at(2.3, 1.5)
    body += pill(one[0] - 122, one[1] - 30, 1, "3 blocks") + badge(two[0], two[1] - 30, 2, radius=15) + pill(three[0] - 34, three[1] + 44, 3, "2 blocks")
    head = at(3.5, 1.5, 1.7)
    left, top = head[0] + 44, head[1] - 34
    body += (f'<g filter="url(#small)"><polygon points="{left + 6},{top + 34} {left + 6},{top + 54} {left - 22},{top + 62}" fill="#fff"/>'
             + rounded(left, top, 158, 58, 22, "#fff") + "</g>"
             + badge(left + 30, top + 29, 4, radius=15) + text(left + 98, top + 39, "Hello!", size=27, weight="900", font=ROUND))
    return frame(1200, 600, "Move your player with Python",
                 "Left: a program called hello.py with four numbered commands. Right: a floating grass island where the player "
                 "starts at a flag, walks 3 blocks, turns right, walks 2 blocks and says Hello. Each move carries the number of its line.",
                 body, "hello")


def setup_journey() -> str:
    """The five pieces, how they talk to each other, and the steps that set them up."""

    body = cloud(70, 50, 18) + cloud(1040, 60, 20) + cloud(250, 120, 12)
    body += heading(600, 70, "How the pieces fit together", 56)
    body += heading(600, 112, "By default, commands stay on your computer.", 24)
    centres = [128, 364, 600, 836, 1072]
    names = [("Your program", BLUE, "You write commands."), ("Python SDK", BLUE, "It sends messages."),
             ("Local doorway", RUST, "127.0.0.1"), ("Remote mod", GREEN, "Fabric loads the mod."),
             ("Minecraft", GREEN, "Your player moves.")]
    scenes = []
    for index, cx in enumerate(centres):
        scene = Blocks(cx, 232, 30)
        middle = index == 2
        kinds = {(1, y): "gold" for y in range(3)} if middle else {}
        scene.island(blob(3, 3), kinds, deep=2, name=f"piece{index}", plants=3 if index < 4 else 4,
                     keep=[(1, 1), (1, 0), (0, 1), (1, 2), (2, 1)] if index < 4 else [(1, 1), (2, 0)])
        scenes.append(scene)
        body += f'<ellipse cx="{cx}" cy="382" rx="92" ry="11" fill="url(#shade)"/>'

    # 1: a laptop with code on its screen
    laptop = scenes[0]
    navy = ("#6d7fd6", "#4a5ab8", "#38459a")
    laptop.box(0.55, 0.78, 0.14, 1.9, 0.16, 1.3, navy, order=1.9, speckle=0)
    screen = f'<g {laptop.on_left(0.55, 0.94, 1.44)}><rect x=".1" y=".1" width="1.7" height="1.08" rx=".06" fill="#16224a"/>'
    for row, (start, width, colour) in enumerate(((0.22, 0.7, "#ff8a5c"), (0.22, 1.1, "#7fd6ff"), (0.4, 0.8, "#c8f08a"), (0.4, 0.5, "#ffd45e"), (0.22, 0.9, "#b39dff"))):
        screen += f'<rect x="{start}" y="{0.24 + row * 0.17}" width="{width}" height=".085" rx=".04" fill="{colour}"/>'
    laptop.flat(screen + "</g>", 1.91)
    laptop.box(0.55, 0.94, 0, 1.9, 1.4, 0.14, navy, order=2.2, speckle=0)
    laptop.flat(polygon([laptop.at(0.72, 1.06, 0.14), laptop.at(2.28, 1.06, 0.14), laptop.at(2.28, 1.72, 0.14), laptop.at(0.72, 1.72, 0.14)], "#2d3987")
                + polygon([laptop.at(1.15, 1.84, 0.14), laptop.at(1.85, 1.84, 0.14), laptop.at(1.85, 2.2, 0.14), laptop.at(1.15, 2.2, 0.14)], "#8f9de6"), 2.21)

    # 2: the SDK, a blue parcel
    parcel = scenes[1]
    blue = ("#5fb0ff", "#1f7ae0", "#165fb8")
    parcel.box(0.85, 0.85, 0, 1.4, 1.4, 1.4, blue, order=3.0, speckle=0.05)
    parcel.flat(polygon([parcel.at(1.4, 0.85, 1.4), parcel.at(1.7, 0.85, 1.4), parcel.at(1.7, 2.25, 1.4), parcel.at(1.4, 2.25, 1.4)], "#eaf4ff")
                + polygon([parcel.at(1.4, 2.25, 1.4), parcel.at(1.7, 2.25, 1.4), parcel.at(1.7, 2.25, 1.05), parcel.at(1.4, 2.25, 1.05)], "#cfe3fa")
                + f'<g {parcel.on_left(0.85, 2.25, 1.4)}><text x=".7" y="1.05" font-size=".62" fill="#fff" text-anchor="middle" font-weight="900" {MONO}>&lt;/&gt;</text></g>', 3.01)

    # 3: the doorway, an arch of gold blocks with light in it
    door = scenes[2]
    gold = KINDS["gold"]
    for level in range(3):
        door.box(0.2, 1.2, level * 0.62, 0.62, 0.62, 0.62, gold, order=1.5 + level * 0.01, key=f"doorl{level}", speckle=0.07)
    light = [door.at(0.82, 1.5, 0), door.at(2.18, 1.5, 0), door.at(2.18, 1.5, 1.86), door.at(0.82, 1.5, 1.86)]
    sparks = "".join(f'<rect x="{door.at(x, 1.5, z)[0]:.1f}" y="{door.at(x, 1.5, z)[1]:.1f}" width="5" height="5" fill="#fff"/>'
                     for x, z in ((1.1, 1.3), (1.5, 1.6), (1.8, 1.1), (1.3, 0.8), (1.9, 1.5)))
    door.flat(polygon(light, "url(#door)") + sparks, 2.6)
    for level in range(3):
        door.box(2.18, 1.2, level * 0.62, 0.62, 0.62, 0.62, gold, order=3.5 + level * 0.01, key=f"doorr{level}", speckle=0.07)
    for index in range(4):
        door.box(0.2 + index * 0.65, 1.2, 1.86, 0.65, 0.62, 0.62, gold, order=3.6 + index * 0.01, key=f"doort{index}", speckle=0.07)
    door.box(0.85, 1.2, 2.48, 1.3, 0.62, 0.3, gold, order=3.7, key="doorcap", speckle=0.07)

    # 4: the mod, a puzzle piece
    piece = scenes[3]
    teal = ("#5fe0bd", "#22b592", "#178e73")
    piece.box(0.9, 0.9, 0, 1.3, 1.3, 1.3, teal, order=3.0, speckle=0.05)
    piece.box(1.3, 1.3, 1.3, 0.5, 0.5, 0.38, teal, order=3.2, speckle=0)
    piece.box(2.2, 1.3, 0.45, 0.34, 0.5, 0.45, teal, order=3.3, speckle=0)
    piece.flat(polygon([piece.at(1.32, 2.2, 0.85), piece.at(1.78, 2.2, 0.85), piece.at(1.78, 2.2, 0.42), piece.at(1.32, 2.2, 0.42)], "#167a63"), 3.01)

    # 5: Minecraft itself
    world = scenes[4]
    world.tree(2, 0, tall=1.1, wide=1.5)
    world.player(1, 1, scale=1.55)

    for index, (scene, cx) in enumerate(zip(scenes, centres)):
        body += scene.svg()
        name, colour, line = names[index]
        body += heading(cx, 420, name, 27, colour)
        body += text(cx, 448, line, size=18, weight="bold", font=MONO if index == 2 else ROUND)
    for index in (0, 3):
        body += big_arrow(centres[index] + 96, 262)
    body += big_arrow(centres[1] + 96, 244) + big_arrow(centres[1] + 96, 292, back=True)
    body += big_arrow(centres[2] + 96, 244) + big_arrow(centres[2] + 96, 292, back=True)

    # The steps
    body += f'<path d="M0,476 a30,30 0 0 1 30,-30 h1140 a30,30 0 0 1 30,30 v140 h-1200 z" fill="#fffaf0" opacity=".93" transform="translate(0,22)"/>'
    body += heading(600, 512, "Seven setup steps", 28)
    steps = [("Fabric", GREEN), ("uv", BLUE), ("Python project", BLUE), ("Install the mod", GREEN),
             ("Start your world", GREEN), ("Run doctor", ORANGE), ("First program", BLUE)]
    left, gap = 96, 168
    body += f'<line x1="{left}" y1="548" x2="{left + gap * 6}" y2="548" stroke="#9fb4dd" stroke-width="3"/>'
    for index, (label, colour) in enumerate(steps):
        x = left + gap * index
        body += badge(x, 548, index + 1, radius=18, colour=colour) + text(x, 590, label, size=18, weight="900", font=ROUND)
    return frame(1200, 606, "How the pieces fit together",
                 "Five floating islands in a row. Your program, a laptop, sends commands to the Python SDK. The SDK sends messages "
                 "through the local doorway at 127.0.0.1 to the Remote mod, which Fabric loads, and the mod moves your player in "
                 "Minecraft. Answers come back the same way. By default, commands stay on your computer. Below are the seven setup "
                 "steps: Fabric, uv, Python project, install the mod, start your world, run doctor, first program.", body, "setup", horizon=0.42)


def safe_stop() -> str:
    """Escape pauses the game, and the mod lets go of every key."""

    body = cloud(80, 46, 20) + cloud(1030, 56, 20) + cloud(760, 110, 12) + cloud(330, 110, 11)
    body += heading(600, 72, "Escape is your stop button", 58)
    centres = [190, 600, 1010]
    labels = [("Press Esc", "At the top left of your keyboard."), ("The game pauses", "The Game Menu opens."),
              ("Your player stops", "The mod releases the keys.")]
    scenes = []
    for index, cx in enumerate(centres):
        scene = Blocks(cx, 206, 34)
        scene.island(blob(4, 4, cut=((0, 0), (3, 3))), deep=3, name=f"stop{index}", plants=6,
                     keep=[(1, 1), (1, 2), (2, 1), (2, 2)] + ([(3, 0), (2, 0), (3, 1)] if index == 2 else []))
        scenes.append(scene)
        body += f'<ellipse cx="{cx}" cy="414" rx="130" ry="13" fill="url(#shade)"/>'

    # 1: a big Esc key
    key = scenes[0]
    key.box(0.55, 0.55, 0, 2.9, 2.9, 0.22, ("#ff9a3d", "#f47a14", "#d4620a"), order=3.0, speckle=0)
    low, high, top = 0.22, 1.05, 0.5
    a0, a1, b0, b1 = 0.65, 3.35, 0.65 + top, 3.35 - top
    at = key.at
    cap = (polygon([at(a0, a1, low), at(a1, a1, low), at(b1, b1, high), at(b0, b1, high)], "#efe2c8", "#d9c9a8", 1)
           + polygon([at(a1, a1, low), at(a1, a0, low), at(b1, b0, high), at(b1, b1, high)], "#dccba9", "#c9b78f", 1)
           + polygon([at(b0, b0, high), at(b1, b0, high), at(b1, b1, high), at(b0, b1, high)], "#fffaf0", "#eadcbf", 1)
           + f'<g {key.on_top(b0, b1, high)}><text x="{(b1 - b0) / 2}" y="{(b1 - b0) / 2 + 0.3}" font-size=".86" fill="{RUST}" '
             f'text-anchor="middle" font-weight="900" {ROUND}>Esc</text></g>')
    key.flat(cap, 3.1)

    # 2: a screen with the Game Menu
    monitor = scenes[1]
    frame_blue = ("#4a5ab8", "#38459a", "#2a357c")
    monitor.box(1.35, 1.7, 0, 1.3, 0.8, 0.14, frame_blue, order=3.3, speckle=0)
    monitor.box(1.8, 1.9, 0.14, 0.4, 0.3, 0.5, frame_blue, order=3.4, speckle=0)
    monitor.box(0.3, 1.75, 0.6, 3.4, 0.3, 2.3, frame_blue, order=3.5, speckle=0)
    menu = (f'<g {monitor.on_left(0.3, 2.05, 2.9)}><rect x=".12" y=".12" width="3.16" height="2.06" rx=".06" fill="#8fd3ff"/>'
            '<rect x=".12" y="1.5" width="3.16" height=".68" fill="#6dbf45"/><rect x=".3" y=".95" width=".5" height=".6" fill="#3f8a3a"/>'
            '<rect x="2.5" y="1.1" width=".6" height=".45" fill="#4a9a3f"/><rect x="2.1" y=".7" width=".5" height=".85" fill="#7d8aa3"/>'
            '<rect x=".12" y=".12" width="3.16" height="2.06" rx=".06" fill="#0b1026" opacity=".5"/>'
            f'<text x="1.7" y=".62" font-size=".3" fill="#fff" text-anchor="middle" font-weight="bold" {MONO}>Game Menu</text>')
    for row, label in enumerate(("Back to Game", "Options...")):
        y = 0.82 + row * 0.56
        menu += (f'<rect x=".62" y="{y}" width="2.16" height=".42" fill="#1b1b1b"/><rect x=".66" y="{y + 0.04}" width="2.08" height=".34" fill="#8a8a8a"/>'
                 f'<text x="1.7" y="{y + 0.3}" font-size=".23" fill="#fff" text-anchor="middle" {MONO}>{label}</text>')
    monitor.flat(menu + "</g>", 3.51)

    # 3: the player stands still under a pause sign
    still = scenes[2]
    still.tree(3, 0, tall=1.3, wide=1.5)
    still.player(1.5, 1.5, scale=1.9)
    for offset in (0.0, 0.42):
        still.box(1.72 + offset, 2.0, 3.35, 0.26, 0.26, 0.85, ("#ffe07a", "#ffc93c", "#eea91d"), order=9 + offset, speckle=0)

    for index, (scene, cx) in enumerate(zip(scenes, centres)):
        body += scene.svg()
        title, line = labels[index]
        wide = len(title) * 17.5
        body += badge(cx - wide / 2 - 6, 451, index + 1, radius=19) + heading(cx - wide / 2 + 24, 462, title, 31, anchor="start")
        body += text(cx, 492, line, size=19, weight="bold", font=ROUND)
    body += big_arrow(362, 290, 62) + big_arrow(776, 290, 62)
    body += '<path d="M0,546 a30,30 0 0 1 30,-30 h1140 a30,30 0 0 1 30,30 v80 h-1200 z" fill="#fffaf0" opacity=".93"/>'
    body += heading(600, 558, "To play again, click Back to Game.", 29)
    return frame(1200, 582, "Escape is your stop button",
                 "Three floating islands. Step 1: press the Esc key at the top left of your keyboard. Step 2: the game pauses and "
                 "the Game Menu opens. Step 3: the mod releases the keys, so your player stops. To play again, click Back to Game.",
                 body, "stop", horizon=0.5)


def main() -> None:
    pictures = {
        IMAGES / "logo.svg": logo(),
        IMAGES / "getting-started" / "hello-code-world.svg": hello_code_world(),
        IMAGES / "getting-started" / "setup-journey.svg": setup_journey(),
        IMAGES / "getting-started" / "safe-stop.svg": safe_stop(),
    }
    for path, svg in pictures.items():
        path.write_text(svg, encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)} ({len(svg) // 1024} KB)")


if __name__ == "__main__":
    main()
