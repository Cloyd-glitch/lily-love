"""lily_bouquet.py - a bouquet of stargazer lilies, drawn with letters.

SPACE pause | R replay | S screenshot | ESC quit
"""
import argparse
from dataclasses import dataclass
from pathlib import Path
import math
import random
import numpy as np
import pygame
from night_sky import NightSky

W, H, FPS = 540, 960, 30
CW, CH = 5, 7                        # size of one letter cell
GW, GH = W // CW, (H + CH - 1) // CH
WORDS = ["lily", "petal", "pollen", "stem", "leaf", "paper", "bow"]
LILY, PETAL, POLLEN, STEM, LEAF, PAPER, BOW = range(7)
STAMEN, ANTHER, BREATH = LILY, POLLEN, LILY
rng = np.random.default_rng(21)

STANZAS = [
    """Between the hands, between the brows,
Between the lips of Love-Lily,
A spirit is born whose birth endows
My blood with fire to burn through me;
Who breathes upon my gazing eyes,
Who laughs and murmurs in mine ear,
At whose least touch my colour flies,
And whom my life grows faint to hear.""",
    """Within the voice, within the heart,
Within the mind of Love-Lily,
A spirit is born who lifts apart
His tremulous wings and looks at me;
Who on my mouth his finger lays,
And shows, while whispering lutes confer,
That Eden of Love's watered ways
Whose winds and spirits worship her.""",
    """Brows, hands, and lips, heart, mind, and voice,
Kisses and words of Love-Lily,—
Oh! bid me with your joy rejoice
Till riotous longing rest in me!
Ah! let not hope be still distraught,
But find in her its gracious goal,
Whose speech Truth knows not from her thought
Nor Love her body from her soul.""",
]
LINES = [line for s in STANZAS for line in s.split("\n")]

#            x    y  size  turn  delay   (listed back to front)
FLOWERS = [(150, 205, 76, 0.15, 2.6), (392, 208, 76, 0.85, 3.2),
           (100, 362, 70, 0.70, 1.8), (442, 360, 72, 0.10, 2.2),
           (272, 318, 112, 0.52, 0.5)]
HANGING_START = len(FLOWERS)
FLOWERS += [(58, 472, 50, 1.10, 2.8), (480, 490, 49, 0.35, 3.5),
            (83, 643, 52, 0.85, 4.0), (450, 655, 51, 0.20, 4.4),
            (328, 438, 54, 0.65, 2.5)]
TRAIL_CONTROLS = [
    ((130, 560), (38, 425)), ((410, 555), (510, 445)),
    ((125, 470), (35, 560)), ((430, 475), (515, 575)),
    ((300, 530), (350, 460)),
]
FLOWER_WARMTH = [0, -8, 5, 0, -4, 8, -5, 4, -7, 10]
TIE = (270, 592)
BLOOM_SECONDS, BLOOM_STEPS = 4.5, 120
SWAY_PIXELS = 6
ART_BOTTOM = 720
WIND_RATE, WIND_LIFT = 2.8, 0.27
FLOWER_REACH, FLOWER_TILT, FOLLOW_SPEED = 30, 0.22, 5.0
PETAL_LIMIT = 100
LYRIC_START, LINE_SECONDS, STANZA_PAUSE = 3.0, 3.3, 1.5
LYRIC_LEFT, LYRIC_Y, LINE_GAP, SLIDE_SECONDS = 36, 798, 29, 0.45
CURRENT_COLOR, HIGHLIGHT_COLOR = (164, 142, 151), (255, 190, 207)
PREVIOUS_COLOR, NEXT_COLOR = (88, 76, 85), (99, 87, 96)


def mix(a, b, t):
    t = np.clip(t, 0, 1)[:, None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def pts(x, y, color, part):
    x, y = np.ravel(x), np.ravel(y)
    col = np.broadcast_to(np.asarray(color, float), (x.size, 3))
    return x, y, col, np.full(x.size, part)


# ---------- flowers ----------
U, V = [a.ravel() for a in np.meshgrid(np.linspace(0, 1, 54),
                                       np.linspace(-1, 1, 34))]


def petal_colors(shade, warmth=0):
    edge = np.clip((np.abs(V) - .63) / .30, 0, 1) + U ** 10 * .85
    col = mix((178, 24 + warmth, 74 - warmth * .4),
              (239, 103 + warmth, 146 - warmth * .4), U * 1.1)
    col = col * (1 - np.clip(edge, 0, 1))[:, None] \
        + np.array((252, 232, 222)) * np.clip(edge, 0, 1)[:, None]
    rib = (np.abs(V) < 0.09) & (U < 0.88)
    col[rib] = (144, 18, 62)
    throat = np.clip((0.27 - U) / 0.27, 0, 1)
    col = mix(col, (176, 186, 80), throat)
    # Small ellipses in petal coordinates survive the coarse letter grid.
    for su, sv in [(0.30, -.48), (.36, .42), (.43, -.63), (.49, .59),
                   (.55, -.35), (.62, .38), (.70, -.55), (.39, .18)]:
        speck = ((U - su) / .024) ** 2 + ((V - sv) / .12) ** 2 < 1
        col[speck] = (100, 6, 39)
    col[np.abs(V) > 0.96] *= 0.55               # separate overlapping petals
    return col * shade * (0.82 + 0.18 * U)[:, None]


# odd petals are wide, the others narrow, like a real lily
PETAL_COLORS = [[petal_colors(1.0 if k % 2 else 0.84, FLOWER_WARMTH[i % len(FLOWER_WARMTH)])
                 for k in range(6)] for i in range(len(FLOWERS))]


def petal(cx, cy, length, width, angle, curl, colors):
    # U goes from base to tip. V goes from one edge to the other.
    # The sine taper makes both ends pointed, with the widest part near the base.
    half = width * np.sin(np.pi * U ** 0.78) ** 0.85 * V
    half *= 1 + 0.05 * np.sin(U * 22) * np.abs(V)
    a = angle + curl * U ** 2
    r = U * length
    x = cx + r * np.cos(a) - half * np.sin(a)
    y = cy + (r * np.sin(a) + half * np.cos(a)) * 0.88
    return pts(x, y, colors, PETAL)


def flower(i, t):
    cx, cy, size, turn, delay = FLOWERS[i]
    b = ease((t - delay) / BLOOM_SECONDS)       # 0 = bud, 1 = open
    out = []
    for k in [0, 2, 4, 1, 3, 5]:                 # narrow ones go behind
        final = turn + k * np.pi / 3
        up = -np.pi / 2
        diff = (final - up + np.pi) % (2 * np.pi) - np.pi
        angle = up + diff * (0.10 + 0.90 * b)
        length = size * (0.62 + 0.38 * b) * (1 if k % 2 else 0.91)
        width = size * (0.36 if k % 2 else 0.22) * (0.45 + 0.55 * b)
        curl = (0.28 if k % 2 else -0.28) * b
        out.append(petal(cx, cy, length, width, angle, curl, PETAL_COLORS[i][k]))

    # Six stamens fan out from the throat. Each has a rust-coloured anther.
    s = np.linspace(0, 1, 40)
    for k in range(6):
        a = turn - 2.0 + k * 0.48
        reach = size * (0.47 + 0.04 * (k % 3)) * b
        x = cx + np.cos(a) * reach * s + np.sin(s * np.pi) * size * 0.035 * b
        y = cy + np.sin(a) * reach * s * 0.8 - np.sin(s * np.pi) * size * 0.08 * b
        out.append(pts(x, y, (196, 208, 112), STAMEN))
        if b > 0.3:
            u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 5))
            keep = (u ** 2 + v ** 2 <= 1)
            # Anthers are long and thin, angled across the filament.
            ox = size * (0.055 * u[keep] * np.cos(a) - 0.022 * v[keep] * np.sin(a))
            oy = size * (0.055 * u[keep] * np.sin(a) + 0.022 * v[keep] * np.cos(a))
            out.append(pts(x[-1] + ox, y[-1] + oy, (168, 72, 28), ANTHER))

    # The single pistil is longer than the stamens and ends in a green stigma.
    x = cx + np.cos(turn - 1.15) * size * 0.66 * b * s
    y = cy + np.sin(turn - 1.15) * size * 0.66 * b * s - np.sin(s * np.pi) * size * 0.05 * b
    out.append(pts(x, y, (184, 208, 106), LILY))
    if b > 0.3:
        ox, oy = np.meshgrid(np.linspace(-3, 3, 5), np.linspace(-3, 3, 5))
        out.append(pts(x[-1] + ox, y[-1] + oy, (136, 186, 86), LILY))
    return out


# ---------- leaves, stems, baby's breath, wrapping ----------
BREATH_AT = [(95, 260), (235, 245), (310, 260), (455, 265), (165, 405),
             (275, 430), (395, 420), (222, 165), (322, 160), (70, 390)]
def stem(x0, y0, x1, y1):
    s = np.linspace(0, 1, 150)
    off = np.linspace(-3, 3, 4)[:, None]
    x = x0 + (x1 - x0) * s + off
    y = y0 + (y1 - y0) * s + off * 0
    return pts(x, y, (70, 112, 56), STEM)


def curved_stem(end, controls):
    s = np.linspace(0, 1, 150)
    a, b = controls
    # A cubic Bézier curve lets the trailing stems bow around the paper.
    x = (1 - s) ** 3 * TIE[0] + 3 * (1 - s) ** 2 * s * a[0] \
        + 3 * (1 - s) * s ** 2 * b[0] + s ** 3 * end[0]
    y = (1 - s) ** 3 * TIE[1] + 3 * (1 - s) ** 2 * s * a[1] \
        + 3 * (1 - s) * s ** 2 * b[1] + s ** 3 * end[1]
    off = np.linspace(-2.5, 2.5, 4)[:, None]
    return pts(x + off, y + off * 0, (70, 112, 56), STEM)


def leaf(angle, length, width, shade):
    a = angle + 0 * U
    half = width * np.sin(np.pi * U) * V
    x = 270 + U * length * np.cos(a) - half * np.sin(a)
    y = 470 + U * length * np.sin(a) + half * np.cos(a)
    col = mix((34, 72, 40), (98, 138, 74), U) * shade
    col[np.abs(V) < 0.08] = (130, 160, 96)
    return pts(x, y, col, LEAF)


GREENERY = [leaf(a, ln, 24, sh) for a, ln, sh in [
    (-2.95, 215, .8), (-2.55, 250, 1), (-2.05, 300, .75), (-1.2, 305, .8),
    (-0.6, 255, 1), (-0.18, 215, .85)]]

BREATH_DOTS = []
for bx, by in BREATH_AT:
    for _ in range(9):
        dx, dy = rng.normal(0, 17, 2)
        ox, oy = np.meshgrid(np.linspace(-3, 3, 3), np.linspace(-3, 3, 3))
        BREATH_DOTS.append(stem(bx, by, bx + dx, by + dy)[:2]
                           + (bx + dx + ox.ravel(), by + dy + oy.ravel()))


def wrapping():
    u, s = np.meshgrid(np.linspace(-1, 1, 180), np.linspace(0, 1, 90))
    u, s = u.ravel(), s.ravel()
    x = 270 + u * (188 * (1 - s) + 24 * s)
    top = 408 + 72 * (1 - u ** 2)
    y = top + s * (600 - top)
    col = mix((222, 190, 146), (122, 92, 68), s)
    col *= (0.82 + 0.18 * np.cos(u * 7))[:, None]          # paper folds
    col[(s < 0.035) | (np.abs(u - 0.35 + s * 0.3) < 0.02)] = (248, 226, 188)
    return pts(x, y, col, PAPER)


def ribbon():
    out = []
    s, w = np.meshgrid(np.linspace(0, 1, 80), np.linspace(-1, 1, 12))
    for side in (-1, 1):
        x = TIE[0] + side * (8 + 32 * s + 5 * np.sin(s * np.pi)) + w * 8
        # The V cut at the end makes the two ribbon tails easy to see.
        y = TIE[1] + 94 * s - 9 * (1 - np.abs(w)) * s ** 12
        col = mix((135, 28, 62), (205, 68, 110), ((w + 1) / 2).ravel())
        out.append(pts(x, y, col, BOW))
    u, v = np.meshgrid(np.linspace(0, 1, 100), np.linspace(-1, 1, 36))
    for side in (-1, 1):
        # The loop fans out from the knot. The outer edge curves back inward.
        x = TIE[0] + side * (6 + 60 * u - 8 * u ** 6 * v ** 2)
        y = TIE[1] - 8 * u + v * (3 + 19 * u ** .7)
        light = .5 + .35 * np.cos(v * np.pi) + .15 * v
        col = mix((117, 18, 49), (239, 96, 139), light.ravel())
        out.append(pts(x, y, col, BOW))
    ox, oy = np.meshgrid(np.linspace(-14, 14, 20), np.linspace(-11, 11, 16))
    radius = (ox / 14) ** 2 + (oy / 11) ** 2
    mask = radius <= 1
    col = mix((102, 18, 47), (244, 112, 151), np.clip(1 - radius[mask], 0, 1) ** .5)
    out.append(pts(TIE[0] + ox[mask], TIE[1] + oy[mask], col, BOW))
    return out


FLOWER_STEMS = [stem(*TIE, f[0], f[1]) for f in FLOWERS[:HANGING_START]]
FLOWER_STEMS += [curved_stem(f[:2], controls)
                 for f, controls in zip(FLOWERS[HANGING_START:], TRAIL_CONTROLS)]
STEM_WEIGHTS = np.tile(np.linspace(0, 1, 150), 4) ** 2
STEMS = [stem(bx, by, *TIE) for bx, by in BREATH_AT] \
    + [stem(TIE[0], TIE[1], TIE[0] + d, 685) for d in (-28, -10, 8, 26)]
WRAP, RIBBON = wrapping(), ribbon()


def combine(parts):
    return tuple(np.concatenate([p[j] for p in parts]) for j in range(4))


def back_parts():
    parts = STEMS + GREENERY
    for d in BREATH_DOTS:
        parts.append(pts(d[0], d[1], (84, 118, 66), STEM))
        parts.append(pts(d[2], d[3], (240, 234, 214), BREATH))
    return parts


def empty_grid():
    return np.zeros((GH, GW, 3), np.uint8), np.full((GH, GW), -1, np.int8)


def point_grid(points, nearest=False):
    grid = empty_grid()
    write_points(grid, points, nearest)
    return grid


def flower_grid(i, t):
    layers = flower(i, t)
    grid = empty_grid()
    for layer in layers[:6]:
        write_points(grid, layer, nearest=True)
    write_points(grid, combine(layers[6:]))
    return grid


def write_points(grid, points, nearest=False):
    x, y, col, part = points
    gx, gy = (x // CW).astype(int), (y // CH).astype(int)
    ok = (gx >= 0) & (gx < GW) & (gy >= 0) & (gy < GH)
    gx, gy, x, y, col, part = gx[ok], gy[ok], x[ok], y[ok], col[ok], part[ok]
    if nearest:
        # The closest sample preserves the margin and speckles at cell scale.
        idx = gy * GW + gx
        distance = (x - (gx + .5) * CW) ** 2 + (y - (gy + .5) * CH) ** 2
        best = np.full(GH * GW, np.inf)
        np.minimum.at(best, idx, distance)
        keep = distance == best[idx]
        gx, gy, col, part = gx[keep], gy[keep], col[keep], part[keep]
    grid[0][gy, gx] = np.clip(col, 0, 255).astype(np.uint8)
    grid[1][gy, gx] = part


def overlay_grid(base, layer):
    colors, parts = layer
    mask = parts >= 0
    base[0][mask] = colors[mask]
    base[1][mask] = parts[mask]


def wind_flower(grid, i, t):
    cx, cy, size, _, delay = FLOWERS[i]
    bloom = float(ease((t - delay) / BLOOM_SECONDS))
    if bloom == 0:
        return grid
    phase = t * WIND_RATE + i * 0.85
    gust = 0.8 + 0.2 * math.sin(t * 0.7 + i)
    lift = math.sin(phase) * WIND_LIFT * bloom * gust
    spread = 1 - 0.07 * (1 - math.cos(phase)) * bloom
    stretch = 1 + 0.06 * math.cos(phase) * bloom

    # Sample the petal grid backwards through a wing-like bend. Both sides
    # rise and fall together, while the flower's centre stays anchored.
    radius = size * 1.5 + 20
    x0, x1 = max(0, int((cx - radius) / CW)), min(GW, int((cx + radius) / CW) + 1)
    y0, y1 = max(0, int((cy - radius) / CH)), min(GH, int((cy + radius) / CH) + 1)
    gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    dx, dy = (gx + .5) * CW - cx, (gy + .5) * CH - cy
    sx = np.rint((cx + dx / spread) / CW - .5).astype(int)
    sy = np.rint((cy + (dy + np.abs(dx) * lift) / stretch) / CH - .5).astype(int)
    valid = (sx >= 0) & (sx < GW) & (sy >= 0) & (sy < GH)
    sx, sy = np.clip(sx, 0, GW - 1), np.clip(sy, 0, GH - 1)
    colors, parts = grid[0].copy(), grid[1].copy()
    local = parts[y0:y1, x0:x1]
    local[local == PETAL] = -1
    # Keep the stamens and pistil in place above the moving petals.
    petals = valid & (grid[1][sy, sx] == PETAL) & (local < 0)
    colors[y0:y1, x0:x1][petals] = grid[0][sy[petals], sx[petals]]
    local[petals] = PETAL
    return colors, parts


def bend_stem(grid, i, motion):
    x, y, colors, parts = FLOWER_STEMS[i]
    dx, dy, _ = motion
    # The base stays tied to the wrap. The tip follows its own flower.
    write_points(grid, (x + dx * STEM_WEIGHTS, y + dy * STEM_WEIGHTS, colors, parts))


def move_flower(grid, i, motion):
    dx, dy, tilt = motion
    if abs(dx) + abs(dy) + abs(tilt) < .001:
        return grid
    cx, cy, size, _, _ = FLOWERS[i]
    radius = size * 1.5 + FLOWER_REACH * 2
    x0, x1 = max(0, int((cx - radius) / CW)), min(GW, int((cx + radius) / CW) + 1)
    y0, y1 = max(0, int((cy - radius) / CH)), min(GH, int((cy + radius) / CH) + 1)
    gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    x, y = (gx + .5) * CW - cx - dx, (gy + .5) * CH - cy - dy
    # Inverse rotation samples the original head at its new position.
    c, s = math.cos(tilt), math.sin(tilt)
    sx = np.rint((cx + c * x + s * y) / CW - .5).astype(int)
    sy = np.rint((cy - s * x + c * y) / CH - .5).astype(int)
    valid = (sx >= 0) & (sx < GW) & (sy >= 0) & (sy < GH)
    sx, sy = np.clip(sx, 0, GW - 1), np.clip(sy, 0, GH - 1)
    result = empty_grid()
    colors, parts = result[0][y0:y1, x0:x1], result[1][y0:y1, x0:x1]
    mask = valid & (grid[1][sy, sx] >= 0)
    colors[mask], parts[mask] = grid[0][sy[mask], sx[mask]], grid[1][sy[mask], sx[mask]]
    return result


# Tiny 3×5 glyphs sit inside the 5×7 cells. Only letters used by WORDS are needed.
GLYPHS = {
    "a": "000/110/001/111/111", "b": "100/100/110/101/110",
    "e": "000/111/111/100/111", "f": "011/010/111/010/010",
    "i": "010/000/010/010/010",
    "l": "110/010/010/010/111", "m": "000/111/111/101/101",
    "n": "000/110/101/101/101", "o": "000/111/101/101/111",
    "p": "000/110/101/110/100", "r": "000/110/100/100/100",
    "s": "000/111/110/011/111", "t": "010/111/010/010/011",
    "w": "000/101/101/111/101", "y": "000/101/111/001/110",
}


# ---------- drawing ----------
class Scene:
    def __init__(self):
        self.serif = pygame.font.SysFont("georgia,dejavuserif", 17, italic=True)
        self.small = pygame.font.SysFont("georgia,dejavuserif", 13)
        self.cache = {}
        self.text_cache = {}
        # Cache letter tiles and their pixel masks for the grid renderer.
        self.glyph_masks = np.zeros((len(WORDS), max(map(len, WORDS)), CH, CW), dtype=bool)
        for part, word in enumerate(WORDS):
            for slot, ch in enumerate(word):
                tile = self.cell(ch, (255, 255, 255))
                self.glyph_masks[part, slot] = pygame.surfarray.array3d(tile)[:, :, 0].T == 255
        self.word_lengths = np.array([len(word) for word in WORDS])
        self.letter_slots = np.arange(GW)[None, :] + 3 * np.arange(GH)[:, None]
        self.tile_surface = pygame.Surface((W, GH * CH))
        self.tile_surface.set_colorkey((0, 0, 0))
        self.back_grid = point_grid(combine(back_parts()))
        self.front_grid = point_grid(WRAP, nearest=True)
        for layer in RIBBON:
            overlay_grid(self.front_grid, point_grid(layer, nearest=True))
        self.flower_grids = [None] * len(FLOWERS)
        self.flower_steps = [-1] * len(FLOWERS)
        self.bloom_frames = None
        self.row_y = np.arange(GH) * CH + CH / 2
        self.sky = NightSky(W, H)
        air_rng = np.random.default_rng(74)
        self.pollen = air_rng.random((45, 3)) * (W, 700, 2 * np.pi)

    def cell(self, ch, color):
        key = (ch, color)
        if key not in self.cache:
            surf = pygame.Surface((CW, CH))
            surf.fill([int(c * 0.60) for c in color])
            bright = tuple(min(255, int(c * 1.15) + 25) for c in color)
            for y, row in enumerate(GLYPHS[ch].split("/")):
                for x, pixel in enumerate(row):
                    if pixel == "1":
                        surf.set_at((x + 1, y + 1), bright)
            self.cache[key] = surf
        return self.cache[key]

    def draw_points(self, screen, points):
        self.draw_grid(screen, point_grid(points))

    def prepare_blooms(self):
        # Rasterise once before playback so blooming stays smooth at 30 fps.
        self.bloom_frames = []
        for i, (_, _, _, _, delay) in enumerate(FLOWERS):
            frames = []
            for step in range(BLOOM_STEPS + 1):
                t = delay + BLOOM_SECONDS * step / BLOOM_STEPS
                frames.append(flower_grid(i, t))
            self.bloom_frames.append(frames)

    def bouquet_grid(self, t, motion=None):
        if motion is None:
            motion = np.zeros((len(FLOWERS), 3))
        grid = empty_grid()
        for i, offset in enumerate(motion):
            bend_stem(grid, i, offset)
        overlay_grid(grid, self.back_grid)
        for i, (_, _, _, _, delay) in enumerate(FLOWERS):
            if i == HANGING_START:
                overlay_grid(grid, self.front_grid)
            step = round(float(np.clip((t - delay) / BLOOM_SECONDS, 0, 1)) * BLOOM_STEPS)
            if self.bloom_frames is not None:
                layer = self.bloom_frames[i][step]
            elif step != self.flower_steps[i]:
                ft = delay + BLOOM_SECONDS * step / BLOOM_STEPS
                self.flower_grids[i] = flower_grid(i, ft)
                self.flower_steps[i] = step
                layer = self.flower_grids[i]
            else:
                layer = self.flower_grids[i]
            head = wind_flower(layer, i, t)
            overlay_grid(grid, move_flower(head, i, motion[i]))

        # Shift whole grid rows by cells. This keeps the letters on the grid
        # and avoids rebuilding thousands of static points every frame.
        sway = np.sin(t * 1.2 + self.row_y * .008)
        sway *= np.clip((600 - self.row_y) / 420, 0, 1) * SWAY_PIXELS / CW
        source = np.arange(GW)[None, :] - np.rint(sway).astype(int)[:, None]
        valid = (source >= 0) & (source < GW)
        source = np.clip(source, 0, GW - 1)
        rows = np.arange(GH)[:, None]
        colors, parts = grid[0][rows, source], grid[1][rows, source]
        parts[~valid] = -1
        return colors, parts

    def draw_grid(self, screen, grid):
        colors, parts = grid
        colors = (colors >> 3) << 3
        safe_parts = np.maximum(parts, 0)
        slots = self.letter_slots % self.word_lengths[safe_parts]
        glyphs = self.glyph_masks[safe_parts, slots]
        base = (colors * .60).astype(np.uint8)
        bright = np.minimum(255, colors * 1.15 + 25).astype(np.uint8)
        tiles = np.where(glyphs[..., None], bright[:, :, None, None, :],
                         base[:, :, None, None, :])
        tiles[parts < 0] = 0
        pixels = tiles.transpose(0, 2, 1, 3, 4).reshape(GH * CH, W, 3)
        pygame.surfarray.blit_array(self.tile_surface, pixels.transpose(1, 0, 2))
        screen.blit(self.tile_surface, (0, 0))

    def draw_sky(self, screen, t):
        self.sky.draw(screen, t)

    def draw_bouquet(self, screen, t, motion=None):
        grid = self.bouquet_grid(t, motion)
        previous_clip = screen.get_clip()
        screen.set_clip((0, 0, W, ART_BOTTOM))
        self.draw_grid(screen, grid)
        screen.set_clip(previous_clip)

    def draw(self, screen, t, motion=None):
        self.draw_sky(screen, t)
        self.draw_bouquet(screen, t, motion)

        for x, y, p in self.pollen:
            px = x + np.sin(t + p) * 14
            py = (y + t * (12 + p * 3)) % 700
            screen.fill((236, 160, 140), (px, py, 3, 3))

    def text_image(self, font, s, color):
        key = (font, s, color)
        if key not in self.text_cache:
            img = font.render(s, True, color)
            max_width = W - 2 * LYRIC_LEFT
            if img.get_width() > max_width:
                k = max_width / img.get_width()
                img = pygame.transform.smoothscale(
                    img, (max_width, max(1, int(img.get_height() * k))))
            self.text_cache[key] = img
        return self.text_cache[key]

    def text(self, screen, font, s, y, color, sweep=None):
        img = self.text_image(font, s, color)
        pos = img.get_rect(midleft=(LYRIC_LEFT, y))
        screen.blit(img, pos)
        if sweep is not None:
            hot = self.text_image(font, s, HIGHLIGHT_COLOR)
            screen.blit(hot, pos, (0, 0, int(pos.w * np.clip(sweep, 0, 1)), pos.h))

    def lyrics(self, screen, t, starts, lengths):
        i = int(np.searchsorted(starts, t, side="right")) - 1
        if i >= 0:
            slide = (1 - ease((t - starts[i]) / SLIDE_SECONDS)) * LINE_GAP
            for off, color in ((-1, PREVIOUS_COLOR), (0, CURRENT_COLOR),
                               (1, NEXT_COLOR), (2, PREVIOUS_COLOR)):
                j = i + off
                if 0 <= j < len(LINES):
                    sweep = None
                    if off == 0:
                        sweep = (t - starts[i]) / lengths[i]
                    self.text(screen, self.serif, LINES[j],
                              LYRIC_Y + off * LINE_GAP + slide, color, sweep)
        self.text(screen, self.small,
                  "Love-Lily  ·  Dante Gabriel Rossetti", 925, (170, 130, 140))


def timings(voices):
    starts, lengths, now = [], [], LYRIC_START
    for i in range(len(LINES)):
        dur = LINE_SECONDS
        if voices[i]:
            dur = max(dur, voices[i].get_length() + 0.5)
        if i and i % 8 == 0:
            now += STANZA_PAUSE
        starts.append(now)
        lengths.append(dur)
        now += dur
    return starts, lengths


def load_audio(here):
    voices, song = [None] * len(LINES), None
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        for i in range(len(LINES)):
            path = here / "voice" / f"{i:02d}.mp3"
            if path.exists():
                try:
                    voices[i] = pygame.mixer.Sound(str(path))
                except pygame.error as e:
                    print(f"Could not load {path.name}: {e}")
        path = here / "song.mp3"
        if path.exists():
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(0.3 if any(voices) else 0.8)
            song = path
    except pygame.error as e:
        print("No audio:", e)
    return voices, song


def viewport(size):
    width, height = size
    scale = min(width / W, height / H)
    w, h = max(1, round(W * scale)), max(1, round(H * scale))
    return pygame.Rect((width - w) // 2, (height - h) // 2, w, h)


def canvas_position(pos, rect):
    return ((pos[0] - rect.x) * W / rect.width,
            (pos[1] - rect.y) * H / rect.height)


@dataclass
class FallingPetal:
    x: float
    y: float
    vx: float
    vy: float
    angle: float
    spin: float
    life: float
    size: int
    age: float = 0


class Interaction:
    def __init__(self):
        self.rng = random.Random(42)
        self.sprites = []
        for size in (0.5, 0.75, 1.05):
            leaf = pygame.Surface((24, 28), pygame.SRCALPHA)
            pygame.draw.polygon(leaf, (211, 69, 115), [
                (5, 3), (13, 5), (19, 11), (19, 17), (14, 23), (9, 25),
                (10, 18), (5, 13), (3, 8)])
            pygame.draw.polygon(leaf, (251, 155, 177), [
                (5, 3), (13, 6), (17, 11), (12, 9), (7, 8)])
            pygame.draw.line(leaf, (155, 39, 78), (7, 7), (13, 21), 1)
            leaf = pygame.transform.scale(leaf, (round(24 * size), round(28 * size)))
            self.sprites.append([pygame.transform.rotate(leaf, a) for a in range(0, 360, 15)])
        self.reset()

    def reset(self):
        self.flowers = np.zeros((len(FLOWERS), 3))
        self.pointer = None
        self.last_pos = None
        self.petals = []

    def leave(self):
        self.pointer = None
        self.last_pos = None

    def move(self, pos, inside):
        x, y = pos
        if not inside:
            self.leave()
            return
        self.pointer = pos
        if self.last_pos is None:
            self.last_pos = pos
            self.drop(x, y)
            return
        ax, ay = self.last_pos
        distance = math.hypot(x - ax, y - ay)
        count = min(8, int(distance / 10))
        if not count:
            return
        for n in range(1, count + 1):
            f = n / count
            self.drop(ax + (x - ax) * f, ay + (y - ay) * f)
        self.last_pos = pos

    def drop(self, x, y):
        r = self.rng
        self.petals.append(FallingPetal(x, y, r.uniform(-24, 24), r.uniform(10, 32),
                                        r.uniform(0, 360), r.uniform(-130, 130),
                                        r.uniform(1.8, 3.1), r.randrange(3)))
        if len(self.petals) > PETAL_LIMIT:
            del self.petals[0]

    def update(self, dt):
        for i, (cx, cy, size, _, _) in enumerate(FLOWERS):
            target = np.zeros(3)
            if self.pointer is not None:
                dx, dy = self.pointer[0] - cx, self.pointer[1] - cy
                distance = math.hypot(dx, dy)
                if distance > 0:
                    reach = min(FLOWER_REACH * (size / 90) ** .35, distance * .18)
                    target[:] = (dx / distance * reach, dy / distance * reach * .7,
                                 math.tanh(dx / 180) * FLOWER_TILT)
            # Each flower has a slightly different response time.
            follow = 1 - math.exp(-FOLLOW_SPEED * (.8 + .09 * i) * dt)
            self.flowers[i] += (target - self.flowers[i]) * follow
        for p in self.petals:
            p.age += dt
            p.x += (p.vx + 15 * math.sin(p.age * 3 + p.angle * .02)) * dt
            p.y += p.vy * dt
            p.vy += 38 * dt
            p.angle += p.spin * dt
        self.petals = [p for p in self.petals if p.age < p.life and p.y < H + 30]

    def draw(self, screen):
        for p in self.petals:
            image = self.sprites[p.size][int(p.angle % 360 / 15)]
            image.set_alpha(int(255 * min(1, (p.life - p.age) / .6)))
            screen.blit(image, image.get_rect(center=(round(p.x), round(p.y))))


def render_frame(scene, canvas, t, starts, lengths, interaction=None):
    scene.draw(canvas, t, interaction.flowers if interaction else None)
    if interaction:
        interaction.draw(canvas)
    scene.lyrics(canvas, t, starts, lengths)
    scene.sky.draw_lyric_stars(canvas, t, ART_BOTTOM)


def main():
    parser = argparse.ArgumentParser(description="A blooming letter bouquet")
    parser.add_argument("--snapshot", type=Path, help="Save one full-size PNG and exit")
    parser.add_argument("--time", type=float, default=18.5, help="Snapshot time in seconds")
    args = parser.parse_args()
    if args.time < 0 or not np.isfinite(args.time):
        parser.error("--time must be a finite, non-negative number")

    if args.snapshot:
        pygame.font.init()
        canvas = pygame.Surface((W, H))
        starts, lengths = timings([None] * len(LINES))
        render_frame(Scene(), canvas, args.time, starts, lengths)
        pygame.image.save(canvas, str(args.snapshot))
        pygame.quit()
        return

    pygame.init()
    here = Path(__file__).resolve().parent
    voices, song = load_audio(here)
    desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
    height = max(1, min(H, desktop_h - 90, (desktop_w - 40) * H // W))
    window = pygame.display.set_mode((max(1, W * height // H), height), pygame.RESIZABLE)
    pygame.display.set_caption("Love-Lily")
    canvas = pygame.Surface((W, H))
    scene = Scene()
    print("Preparing bloom animation...")
    scene.prepare_blooms()
    clock = pygame.time.Clock()
    interaction = Interaction()
    starts, lengths = timings(voices)
    t, spoken, paused, running = 0.0, -1, False, True
    if song:
        pygame.mixer.music.play()

    while running:
        dt = clock.tick(FPS) / 1000
        screenshot = False
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            if e.type == pygame.MOUSEMOTION:
                if not paused:
                    rect = viewport(window.get_size())
                    interaction.move(canvas_position(e.pos, rect), rect.collidepoint(e.pos))
                continue
            if e.type == pygame.WINDOWLEAVE:
                interaction.leave()
            if e.type != pygame.KEYDOWN:
                continue
            if e.key == pygame.K_ESCAPE:
                running = False
            elif e.key == pygame.K_SPACE:
                paused = not paused
                interaction.last_pos = None
                if pygame.mixer.get_init():
                    if paused:
                        pygame.mixer.pause()
                        pygame.mixer.music.pause()
                    else:
                        pygame.mixer.unpause()
                        pygame.mixer.music.unpause()
            elif e.key == pygame.K_r:
                t, spoken, paused = 0.0, -1, False
                interaction.reset()
                if pygame.mixer.get_init():
                    pygame.mixer.stop()
                    pygame.mixer.unpause()
                    if song:
                        pygame.mixer.music.play()
            elif e.key == pygame.K_s:
                screenshot = True
        if not running:
            break
        if not paused:
            step = min(dt, 0.1)
            t += step
            interaction.update(step)
        i = int(np.searchsorted(starts, t, side="right")) - 1
        if i > spoken:
            spoken = i
            if voices[i]:
                voices[i].play()
        render_frame(scene, canvas, t, starts, lengths, interaction)
        if screenshot:
            pygame.image.save(canvas, str(here / "lily_shot.png"))
        rect = viewport(window.get_size())
        window.fill((8, 6, 10))
        window.blit(pygame.transform.smoothscale(canvas, rect.size), rect)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
