# Vibe Coding a Blooming Lily Bouquet in Python

Stargazer lilies made of letters that bloom and sway, while Dante Gabriel Rossetti's *Love-Lily* plays line by line like song lyrics.

![Preview](preview.png)

## How the effect works

The reel looks like 3D art, but you can get the same look with a simple loop:

1. **Make points.** Math describes each petal, leaf and ribbon as thousands of coloured dots (NumPy).
2. **Snap them to a grid.** Each 5×7 pixel cell keeps the colour of the last dot that landed in it.
3. **Draw a letter per cell.** Petals spell `lily`, leaves spell `leaf`, and so on (Pygame).
4. **Change the points over time.** That gives you blooming and swaying, redrawn up to 30 times a second.

## Step 1: Set up

```bash
mkdir lily && cd lily
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install pygame-ce numpy
```

## Step 2: Vibe code it, one layer at a time

Paste one prompt, run the code, fix what looks wrong, then move on. Don't ask for everything at once.

**Prompt 1: the letter canvas**
> Using Python, pygame-ce and NumPy, make a 540x960 window at 30 fps with a near-black background. Write a renderer that takes arrays of x, y, RGB colour and part ID, snaps them to 5x7 pixel cells, and draws one letter per filled cell, spelled from a word for that part. Cache the letter surfaces. Test it with a pink circle.

✅ Check: a circle made of tiny letters.

**Prompt 2: one petal**
> Replace the circle with one lily petal as a parametric surface: u runs from base to tip, v from edge to edge. Pointed tip, slightly wavy edge, deep pink centre, cream margins, a darker midrib, a yellow-green throat and random crimson speckles.

✅ Check: it reads as a lily petal, not an oval.

**Prompt 3: a full flower**
> Build a stargazer lily from 6 petals, 3 wide and 3 narrow behind them, 60 degrees apart and curled at the tips. Add 6 curved stamens with rust anthers and one green-tipped pistil.

**Prompt 4: blooming**
> Add a bloom value from 0 to 1 with smoothstep easing. At 0 the petals are short, narrow and pointing up as a bud. At 1 they are fully open. Stamens grow as it opens.

**Prompt 5: the bouquet**
> Place 5 lilies (one large in front), each with its own rotation and bloom delay. Draw back to front: stems, leaves, baby's breath, flowers, kraft paper cone, ribbon bow. Sway the top more than the base.

**Prompt 6: atmosphere**
> Add a glowing moon at the top left, twinkling stars and slowly falling pink pollen.

**Prompt 7: the lyrics**
> Under the bouquet, show the poem I paste below like a lyrics app: previous line dim, current line filling with pink from left to right, next line faint. Lines slide up smoothly, with a short pause between stanzas. SPACE pauses, R replays.

Paste the poem after this prompt (it's in the `STANZAS` variable below).

**Prompt 8: voice and music (optional)**
> Write a second script that uses edge-tts to save one MP3 per poem line. Play each file when its line appears and make the line last at least as long as the audio. Also play song.mp3 quietly if it exists.

## Step 3: The finished code

Save this as `lily_bouquet.py`. It's also attached as a separate file.

```python
"""lily_bouquet.py - a bouquet of stargazer lilies, drawn with letters.

SPACE pause | R replay | S screenshot | ESC quit
"""
import os
import numpy as np
import pygame

W, H, FPS = 540, 960, 30
CW, CH = 5, 7                        # size of one letter cell
GW, GH = W // CW, H // CH + 1
WORDS = ["lily", "petal", "pollen", "stem", "leaf", "paper", "bow", "breath"]
PETAL, STAMEN, ANTHER, STEM, LEAF, PAPER, BOW, BREATH = range(8)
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
TIE = (270, 592)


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


def petal_colors(shade):
    edge = np.abs(V) ** 4 * 1.3 + U ** 6 * 0.8
    col = mix((196, 36, 92), (232, 112, 146), U * 1.2)
    col = col * (1 - np.clip(edge, 0, 1))[:, None] \
        + np.array((252, 232, 222)) * np.clip(edge, 0, 1)[:, None]
    rib = (np.abs(V) < 0.07) & (U < 0.8)
    col[rib] = (160, 24, 72)
    throat = np.clip((0.22 - U) / 0.22, 0, 1)
    col = mix(col, (176, 186, 80), throat)
    speck = (rng.random(U.size) < 0.07) & (U > 0.16) & (U < 0.58) \
        & (np.abs(V) < 0.68)
    col[speck] = (105, 8, 45)
    col[np.abs(V) > 0.95] *= 0.6                # outline between petals
    return col * shade * (0.82 + 0.18 * U)[:, None]


# odd petals are wide, the others narrow, like a real lily
PETAL_COLORS = [[petal_colors(1.0 if k % 2 else 0.84) for k in range(6)]
                for _ in FLOWERS]


def flower(i, t):
    cx, cy, size, turn, delay = FLOWERS[i]
    b = ease((t - delay) / 4.5)                  # 0 = bud, 1 = open
    out = []
    for k in [0, 2, 4, 1, 3, 5]:                 # narrow ones go behind
        final = turn + k * np.pi / 3
        up = -np.pi / 2
        diff = (final - up + np.pi) % (2 * np.pi) - np.pi
        angle = up + diff * (0.10 + 0.90 * b)
        length = size * (0.62 + 0.38 * b)
        width = size * (0.31 if k % 2 else 0.21) * (0.45 + 0.55 * b)
        half = width * np.sin(np.pi * U ** 0.78) ** 0.85 * V
        half *= 1 + 0.05 * np.sin(U * 22) * np.abs(V)       # wavy edge
        curl = (0.28 if k % 2 else -0.28) * b
        a = angle + curl * U ** 2
        r = U * length
        x = cx + r * np.cos(a) - half * np.sin(a)
        y = cy + (r * np.sin(a) + half * np.cos(a)) * 0.88
        out.append(pts(x, y, PETAL_COLORS[i][k], PETAL))

    # stamens, anthers and the pistil appear as the flower opens
    s = np.linspace(0, 1, 40)
    for k in range(6):
        a = turn - 1.55 + k * 0.34
        reach = size * (0.52 if k != 3 else 0.68) * b
        x = cx + np.cos(a) * reach * s + np.sin(s * np.pi) * 5
        y = cy + np.sin(a) * reach * s * 0.8 - np.sin(s * np.pi) * 9 * b
        out.append(pts(x, y, (196, 208, 112), STAMEN))
        if b > 0.3:
            ox, oy = np.meshgrid(np.linspace(-4, 4, 5), np.linspace(-2, 2, 3))
            tip = (120, 174, 82) if k == 3 else (150, 62, 24)
            out.append(pts(x[-1] + ox, y[-1] + oy, tip, ANTHER))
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
    u, v = np.meshgrid(np.linspace(0, np.pi, 90), np.linspace(.45, 1, 14))
    for side in (-1, 1):
        x = TIE[0] + side * np.sin(u) * v * 66
        y = TIE[1] - np.sin(2 * u) * v * 24
        out.append(pts(x, y, (178, 46, 88), BOW))
        s, w = np.meshgrid(np.linspace(0, 1, 60), np.linspace(-7, 7, 6))
        out.append(pts(TIE[0] + side * s * 40 + w, TIE[1] + s * 98,
                       (150, 36, 74), BOW))
    ox, oy = np.meshgrid(np.linspace(-13, 13, 12), np.linspace(-9, 9, 9))
    out.append(pts(TIE[0] + ox, TIE[1] + oy, (214, 82, 120), BOW))
    return out


STEMS = [stem(f[0], f[1], *TIE) for f in FLOWERS] \
    + [stem(bx, by, *TIE) for bx, by in BREATH_AT] \
    + [stem(TIE[0], TIE[1], TIE[0] + d, 685) for d in (-28, -10, 8, 26)]
WRAP, RIBBON = wrapping(), ribbon()


def bouquet(t):
    parts = STEMS + GREENERY
    for d in BREATH_DOTS:
        parts.append(pts(d[0], d[1], (84, 118, 66), STEM))
        parts.append(pts(d[2], d[3], (240, 234, 214), BREATH))
    for i in range(len(FLOWERS)):
        parts = parts + flower(i, t)
    parts = parts + [WRAP] + RIBBON
    x, y, col, part = (np.concatenate([p[j] for p in parts]) for j in range(4))
    x = x + np.sin(t * 1.2 + y * 0.008) * np.clip((600 - y) / 420, 0, 1) * 6
    return x, y, col, part


# ---------- drawing ----------
class Scene:
    def __init__(self):
        self.mono = pygame.font.SysFont(
            "consolas,dejavusansmono,couriernew", 8, bold=True)
        self.serif = pygame.font.SysFont("georgia,dejavuserif", 22, italic=True)
        self.small = pygame.font.SysFont("georgia,dejavuserif", 14)
        self.cache = {}
        self.stars = rng.random((110, 3)) * (W, 700, 6.28)
        self.pollen = rng.random((45, 3)) * (W, 700, 6.28)
        self.glow = pygame.Surface((200, 200))
        for r in range(100, 0, -3):
            f = (1 - r / 100) ** 2
            pygame.draw.circle(self.glow, (int(150 * f), int(88 * f),
                                           int(20 * f)), (100, 100), r)

    def cell(self, ch, color):
        key = (ch, color)
        if key not in self.cache:
            surf = pygame.Surface((CW, CH))
            surf.fill([int(c * 0.78) for c in color])
            bright = [min(255, int(c * 1.3) + 35) for c in color]
            glyph = self.mono.render(ch, True, bright)
            surf.blit(glyph, glyph.get_rect(center=(CW // 2, CH // 2)))
            self.cache[key] = surf
        return self.cache[key]

    def draw(self, screen, t):
        screen.fill((8, 6, 10))
        screen.blit(self.glow, (-30, -30), special_flags=pygame.BLEND_ADD)
        pygame.draw.circle(screen, (255, 214, 110), (70, 70), 15)
        for x, y, p in self.stars:
            g = int(60 + 50 * np.sin(t * 2 + p))
            screen.fill((g, g, g + 20), (x, y, 2, 2))

        # points -> letter grid (later points cover earlier ones)
        x, y, col, part = bouquet(t)
        gx, gy = (x // CW).astype(int), (y // CH).astype(int)
        ok = (gx >= 0) & (gx < GW) & (gy >= 0) & (gy < GH)
        idx = gy[ok] * GW + gx[ok]
        grid_col = np.zeros((GW * GH, 3), np.int16)
        grid_part = np.full(GW * GH, -1, np.int8)
        grid_col[idx] = (np.clip(col[ok], 0, 255).astype(np.int16) >> 3) << 3
        grid_part[idx] = part[ok]

        cells = np.nonzero(grid_part >= 0)[0]
        blits = []
        for c, p, rgb in zip(cells.tolist(), grid_part[cells].tolist(),
                             grid_col[cells].tolist()):
            cy, cx = divmod(c, GW)
            word = WORDS[p]
            ch = word[(cx + cy * 3) % len(word)]
            blits.append((self.cell(ch, tuple(rgb)), (cx * CW, cy * CH)))
        screen.blits(blits, False)

        for x, y, p in self.pollen:
            px = x + np.sin(t + p) * 14
            py = (y + t * (12 + p * 3)) % 700
            screen.fill((236, 160, 140), (px, py, 3, 3))

    def text(self, screen, font, s, y, color, sweep=None):
        img = font.render(s, True, color)
        if img.get_width() > W - 30:
            k = (W - 30) / img.get_width()
            img = pygame.transform.smoothscale(
                img, (W - 30, int(img.get_height() * k)))
        pos = img.get_rect(center=(W // 2, y))
        screen.blit(img, pos)
        if sweep is not None:                        # karaoke highlight
            hot = img.copy()
            hot.fill((255, 190, 205, 255), special_flags=pygame.BLEND_RGB_MAX)
            screen.blit(hot, pos, (0, 0, int(pos.w * sweep), pos.h))

    def lyrics(self, screen, t, starts, lengths):
        i = int(np.searchsorted(starts, t, side="right")) - 1
        if i >= 0:
            slide = (1 - ease((t - starts[i]) / 0.45)) * 46
            for off, shade in ((-1, 75), (0, 135), (1, 85)):
                j = i + off
                if 0 <= j < len(LINES):
                    sweep = None
                    if off == 0:
                        sweep = min(1, (t - starts[i]) / (lengths[i] * 0.8))
                    self.text(screen, self.serif, LINES[j],
                              795 + off * 46 + slide,
                              (shade, shade, shade), sweep)
        self.text(screen, self.small,
                  "Love-Lily  ·  Dante Gabriel Rossetti", 925, (170, 130, 140))


def timings(voices):
    starts, lengths, now = [], [], 3.0
    for i in range(len(LINES)):
        dur = 3.3
        if voices[i]:
            dur = max(dur, voices[i].get_length() + 0.5)
        if i and i % 8 == 0:
            now += 1.5                               # breathe between stanzas
        starts.append(now)
        lengths.append(dur)
        now += dur
    return starts, lengths


def main():
    pygame.init()
    here = os.path.dirname(os.path.abspath(__file__))
    voices, song = [None] * len(LINES), None
    try:
        pygame.mixer.init()
        for i in range(len(LINES)):
            path = os.path.join(here, "voice", f"{i:02d}.mp3")
            if os.path.exists(path):
                voices[i] = pygame.mixer.Sound(path)
        song = os.path.join(here, "song.mp3")
        if os.path.exists(song):
            pygame.mixer.music.load(song)
            pygame.mixer.music.set_volume(0.3 if any(voices) else 0.8)
        else:
            song = None
    except pygame.error as e:
        print("No audio:", e)

    height = min(H, pygame.display.Info().current_h - 90)    # fit laptops
    window = pygame.display.set_mode((W * height // H, height))
    pygame.display.set_caption("Love-Lily")
    canvas = pygame.Surface((W, H))
    scene, clock = Scene(), pygame.time.Clock()
    starts, lengths = timings(voices)
    t, spoken, paused, running = 0.0, -1, False, True
    if song:
        pygame.mixer.music.play()

    while running:
        dt = clock.tick(FPS) / 1000
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            if e.type != pygame.KEYDOWN:
                continue
            if e.key == pygame.K_ESCAPE:
                running = False
            elif e.key == pygame.K_SPACE:
                paused = not paused
                if pygame.mixer.get_init():
                    if paused:
                        pygame.mixer.pause()
                        pygame.mixer.music.pause()
                    else:
                        pygame.mixer.unpause()
                        pygame.mixer.music.unpause()
            elif e.key == pygame.K_r:
                t, spoken, paused = 0.0, -1, False
                if pygame.mixer.get_init():
                    pygame.mixer.stop()
                    if song:
                        pygame.mixer.music.play()
            elif e.key == pygame.K_s:
                pygame.image.save(canvas, os.path.join(here, "lily_shot.png"))
        if not paused:
            t += min(dt, 0.1)
        i = int(np.searchsorted(starts, t, side="right")) - 1
        if i > spoken:
            spoken = i
            if voices[i]:
                voices[i].play()
        scene.draw(canvas, t)
        scene.lyrics(canvas, t, starts, lengths)
        pygame.transform.smoothscale(canvas, window.get_size(), window)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
```

Run it:

```bash
python lily_bouquet.py
```

Keys: **SPACE** pause, **R** replay, **S** screenshot, **ESC** quit.

## Step 4: Have the poem read aloud (optional)

Save this as `make_voice.py` in the same folder:

```python
"""Creates voice/00.mp3 ... voice/23.mp3, one per poem line. Needs internet."""
import asyncio
import os
import edge_tts
from lily_bouquet import LINES

VOICE = "en-GB-SoniaNeural"          # male: "en-GB-RyanNeural"


async def main():
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice")
    os.makedirs(folder, exist_ok=True)
    for i, line in enumerate(LINES):
        speech = edge_tts.Communicate(line, VOICE, rate="-12%")
        await speech.save(os.path.join(folder, f"{i:02d}.mp3"))
        print(i + 1, line)


asyncio.run(main())
```

```bash
pip install edge-tts
python make_voice.py
python lily_bouquet.py
```

`edge-tts` uses Microsoft's online voices, so you need internet while generating. For background music, drop a `song.mp3` into the folder.

## Step 5: Make it yours

| What to change | Where |
|---|---|
| Flower positions, size, bloom delay | `FLOWERS` |
| Petal colours and speckles | `petal_colors()` |
| Words that form the picture | `WORDS` |
| Reading speed | `dur = 3.3` in `timings()` |
| Sway strength | the `* 6` in `bouquet()` |
| Sharper detail (slower) | `CW, CH = 4, 6` |

## Step 6: Record it as a reel

On Windows, start the script, press **Win + Alt + R** to record with Game Bar, then press **R** in the animation to restart from the bud. OBS Studio also works. The full poem runs about a minute and a half, longer with voice.

## When the AI gets it wrong

Describe what you **see**, and attach a screenshot.

- "The petals merge into a pink blob. Add a darker outline to each petal and space the flowers apart."
- "It's choppy. Time each part of the frame, then optimise the slowest one without changing the look."
- "The lyrics overlap the ribbon. Move only the lyrics down."

When something works, commit it with git so a bad prompt can't cost you a good version.
