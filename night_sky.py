"""Procedural moonlight, planets, nebulae and changing constellations."""
import math

import numpy as np
import pygame


CONSTELLATION_SECONDS, CONSTELLATION_FADE = 14.0, 4.0
CONSTELLATIONS = [
    ("Orion", [(.18, .03), (.74, .05), (.33, .42), (.47, .46), (.60, .42),
               (.20, .95), (.74, .96), (.12, .26), (.86, .24), (.46, .66), (.49, .78)],
     [(0, 2), (1, 4), (2, 3), (3, 4), (2, 5), (4, 6), (0, 7), (1, 8),
      (3, 9), (9, 10)]),
    ("Scorpius", [(0, .16), (.13, .03), (.19, .21), (.08, .34), (.34, .25),
                  (.49, .39), (.57, .57), (.62, .77), (.74, .94), (.90, .90),
                  (1, .72), (.94, .59), (.86, .64)],
     [(0, 2), (1, 2), (3, 2), (2, 4), (4, 5), (5, 6), (6, 7), (7, 8),
      (8, 9), (9, 10), (10, 11), (11, 12)]),
    ("Cygnus", [(.50, .02), (.51, .26), (.48, .46), (.50, .70), (.52, .98),
                (.30, .37), (.11, .28), (0, .38), (.72, .33), (.90, .22), (1, .31)],
     [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (5, 6), (6, 7),
      (2, 8), (8, 9), (9, 10)]),
    ("Pegasus", [(.28, .12), (.64, .08), (.70, .61), (.31, .68), (.12, .84),
                 (.04, .68), (.03, .48), (.85, .15), (.98, .27), (.89, .44),
                 (.83, .78), (.95, .96)],
     [(0, 1), (1, 2), (2, 3), (3, 0), (3, 4), (4, 5), (5, 6), (1, 7),
      (7, 8), (8, 9), (2, 10), (10, 11)]),
    ("Draco", [(0, .70), (.13, .51), (.24, .60), (.34, .84), (.48, .93),
               (.60, .76), (.58, .49), (.48, .28), (.58, .08), (.76, .05),
               (.86, .20), (.74, .36), (.92, .43), (1, .30)],
     [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8),
      (8, 9), (9, 10), (10, 11), (11, 8), (10, 12), (12, 13)]),
    ("Ursa Major", [(0, .31), (.13, .22), (.26, .34), (.39, .47), (.61, .48),
                    (.68, .87), (.93, .89), (1, .48), (.79, .22), (.58, .09),
                    (.36, .07)],
     [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 4),
      (7, 8), (8, 9), (9, 10), (10, 3)]),
]


def rgba_surface(rgb, alpha):
    """Convert arrays in image (row, column) order to a Pygame surface."""
    rgba = np.empty((*alpha.shape, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    return pygame.image.frombuffer(rgba.tobytes(), (alpha.shape[1], alpha.shape[0]), "RGBA").copy()


def noise_field(rng, width, height, spacing):
    """Smoothly interpolate a small random grid into a cloud texture."""
    x = np.arange(width) / spacing
    y = np.arange(height) / spacing
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    grid = rng.random((iy[-1] + 2, ix[-1] + 2))
    top = grid[iy[:, None], ix] * (1 - fx) + grid[iy[:, None], ix + 1] * fx
    bottom = grid[iy[:, None] + 1, ix] * (1 - fx) + grid[iy[:, None] + 1, ix + 1] * fx
    return top * (1 - fy[:, None]) + bottom * fy[:, None]


def nebula(rng, width, height, dark, bright):
    y, x = np.mgrid[-1:1:complex(height), -1:1:complex(width)]
    cloud = sum(noise_field(rng, width, height, s) * w
                for s, w in [(48, .45), (24, .28), (12, .17), (6, .10)])
    # A curved ridge and several scales of noise make wispy clouds.
    ridge = np.exp(-((y - .25 * np.sin(x * 4 + cloud * 3)) / .47) ** 2)
    envelope = np.exp(-2.7 * (x * x + y * y))
    density = np.clip((cloud - .22) * 1.9, 0, 1) * ridge * envelope
    tint = np.clip(cloud * 1.4, 0, 1)[..., None]
    rgb = np.array(dark) * (1 - tint) + np.array(bright) * tint
    return rgba_surface(rgb, density * 170)


def moonlight():
    y, x = np.mgrid[0:260, 0:420]
    dx, dy = x - 70, y - 70
    distance = np.hypot(dx, dy)
    angle = np.arctan2(dy, dx)
    fan = np.exp(-((angle - .38) / .75) ** 2)
    rays = sum(np.exp(-((angle - a) / w) ** 2) for a, w in
               [(.02, .045), (.22, .035), (.47, .07), (.72, .045)])
    alpha = (12 + 45 * rays) * fan * np.exp(-distance / 125) * (1 - np.exp(-distance / 12))
    return rgba_surface((135, 148, 165), alpha)


def moon_halo():
    y, x = np.mgrid[0:140, 0:140]
    r = np.hypot(x - 70, y - 70)
    alpha = 58 * np.exp(-(r / 35) ** 2) * np.clip((70 - r) / 12, 0, 1)
    return rgba_surface((130, 143, 160), alpha)


def moon_surface():
    n, radius = 72, 26
    y, x = np.mgrid[0:n, 0:n]
    nx, ny = (x - 36) / radius, (y - 36) / radius
    r2 = nx * nx + ny * ny
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    light = np.clip(-.84 * nx + .18 * ny - .50 * nz, 0, 1)
    rng = np.random.default_rng(19)
    texture = (noise_field(rng, n, n, 13) * .6
               + noise_field(rng, n, n, 5) * .3 + noise_field(rng, n, n, 2) * .1)
    detail = (texture - .5) * 32
    for cx, cy, radius_px in [(24, 22, 5), (19, 39, 4), (30, 48, 3),
                               (42, 27, 4), (46, 43, 3), (29, 29, 2)]:
        d = np.hypot(x - cx, y - cy) / radius_px
        detail -= 15 * np.exp(-(d / .7) ** 2)
        detail += 10 * np.exp(-((d - 1) / .18) ** 2)
    # Dark ejecta rays spread out from a few crater centres.
    for cx, cy in [(23, 30), (31, 48)]:
        d = np.hypot(x - cx, y - cy)
        a = np.arctan2(y - cy, x - cx)
        spokes = np.maximum(0, np.cos(a * 11 + np.sin(a * 5))) ** 8
        detail -= 13 * spokes * np.exp(-d / 18) * (1 - np.exp(-d / 3))
    gray = np.clip(29 + 13 * nz + 134 * light + detail * (.45 + light), 16, 195)
    rgb = np.stack((gray * .94, gray * .98, gray * 1.04), axis=-1)
    alpha = np.clip(radius + .5 - np.hypot(x - 36, y - 36), 0, 1) * 255
    return rgba_surface(rgb, alpha)


def planet(radius, base, ring=False, rocky=False):
    n = radius * 2 + 4
    y, x = np.mgrid[0:n, 0:n]
    nx, ny = (x - (n - 1) / 2) / radius, (y - (n - 1) / 2) / radius
    r2 = nx * nx + ny * ny
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    light = np.clip(-.48 * nx - .55 * ny + .68 * nz, 0, 1)
    if rocky:
        bands = .88 + .12 * np.sin(nx * 21 + np.sin(ny * 14) * 2)
    else:
        bands = .84 + .16 * np.sin(ny * 19 + np.sin(nx * 4) * 1.6)
    rgb = np.array(base) * ((.22 + .78 * light) * bands)[..., None]
    alpha = np.clip((1 - np.sqrt(r2)) * radius + .5, 0, 1) * 255
    ball = rgba_surface(rgb, alpha)
    if not ring:
        return ball
    # Put the near half of the rings in front of the sphere.
    side = radius * 4 + 12
    rings = pygame.Surface((side, side), pygame.SRCALPHA)
    center = side // 2
    for scale, color, width in [(1.92, (174, 139, 115, 210), 2),
                                (1.68, (213, 177, 143, 230), 3),
                                (1.40, (155, 120, 105, 200), 2)]:
        rx, ry = round(radius * scale), max(2, round(radius * scale * .28))
        pygame.draw.ellipse(rings, color, (center - rx, center - ry, rx * 2, ry * 2), width)
    result = rings.copy()
    result.blit(ball, ball.get_rect(center=(center, center)))
    lower = pygame.Rect(0, center, side, side - center)
    result.blit(rings, lower, lower)
    return pygame.transform.rotozoom(result, 17, 1)


class NightSky:
    def __init__(self, width, height):
        self.width, self.height = width, height
        rng = np.random.default_rng(73)
        self.stars = rng.random((135, 5))
        self.lyric_stars = rng.random((34, 4))
        self.clouds = []
        for w, h, dark, bright, angle, pos in [
            (310, 145, (61, 36, 104), (175, 96, 178), -15, (355, 107)),
            (235, 145, (21, 75, 104), (75, 167, 187), 35, (57, 400)),
            (270, 120, (92, 42, 83), (200, 94, 133), -28, (466, 555)),
        ]:
            cloud = pygame.transform.rotozoom(nebula(rng, w, h, dark, bright), angle, 1)
            self.clouds.append((cloud, cloud.get_rect(center=pos)))
        self.rays, self.halo, self.moon = moonlight(), moon_halo(), moon_surface()
        self.planets = [
            (planet(18, (222, 171, 125), ring=True), (448, 76)),
            (planet(10, (157, 119, 194), rocky=True), (37, 265)),
            (planet(13, (94, 181, 193)), (499, 475)),
            (planet(8, (209, 120, 113), rocky=True), (71, 610)),
        ]
        self.constellation_layer = pygame.Surface((width, height), pygame.SRCALPHA)

    def draw_stars(self, screen, t):
        for x, y, phase, size, speed in self.stars:
            p = phase * 2 * math.pi
            px = int(x * self.width + 9 * math.sin(t * .6 + p)) % self.width
            py = int(y * self.height + t * (12 + speed * 42)) % self.height
            r = 1 + size * 3
            light = .55 + .45 * math.sin(t * 2 + p) ** 2
            color = tuple(int(c * light) for c in (220, 198, 211))
            if r < 2:
                pygame.draw.circle(screen, color, (px, py), 1)
            else:
                r = int(r)
                pygame.draw.polygon(screen, color, [
                    (px, py - r), (px + 1, py - 1), (px + r, py),
                    (px + 1, py + 1), (px, py + r), (px - 1, py + 1),
                    (px - r, py), (px - 1, py - 1)])

    def constellation_positions(self, index, t):
        _, points, _ = CONSTELLATIONS[index % len(CONSTELLATIONS)]
        # Each new pattern enters with the falling star stream. The next one
        # is already moving while the two patterns crossfade.
        age = t - index * CONSTELLATION_SECONDS
        top = -30 + age * 10
        left = 108 + 24 * math.sin(t * .13 + index * 1.2)
        return [(round(left + x * 315), round(top + y * 115)) for x, y in points]

    def draw_constellation(self, screen, index, opacity, t):
        _, points, edges = CONSTELLATIONS[index % len(CONSTELLATIONS)]
        layer = self.constellation_layer
        layer.fill((0, 0, 0, 0))
        positions = self.constellation_positions(index, t)
        for a, b in edges:
            pygame.draw.line(layer, (130, 157, 194, round(90 * opacity)),
                             positions[a], positions[b], 1)
        for j, (x, y) in enumerate(positions):
            a = opacity * (.78 + .22 * math.sin(t * 2 + j) ** 2)
            pygame.draw.line(layer, (144, 172, 211, round(95 * a)), (x, y), (x - 2, y - 9))
            pygame.draw.circle(layer, (132, 164, 218, round(55 * a)), (x, y), 5)
            pygame.draw.circle(layer, (201, 217, 244, round(230 * a)), (x, y), 2)
            pygame.draw.line(layer, (225, 232, 255, round(180 * a)), (x - 4, y), (x + 4, y))
            pygame.draw.line(layer, (225, 232, 255, round(180 * a)), (x, y - 4), (x, y + 4))
        screen.blit(layer, (0, 0))

    def draw_lyric_stars(self, screen, t, top):
        layer = self.constellation_layer
        layer.fill((0, 0, 0, 0))
        for x, y, phase, speed in self.lyric_stars:
            px = round(x * self.width + 8 * math.sin(t * .6 + phase * 6))
            py = round(top + (y * (self.height - top) + t * (9 + speed * 16)) % (self.height - top))
            a = round(48 + 35 * math.sin(t * 1.8 + phase * 6) ** 2)
            pygame.draw.line(layer, (155, 177, 210, a // 2), (px - 1, py - 4), (px, py))
            pygame.draw.circle(layer, (195, 205, 227, a), (px, py), 1)
        screen.blit(layer, (0, 0))

    def draw(self, screen, t):
        screen.fill((8, 6, 10))
        for cloud, rect in self.clouds:
            screen.blit(cloud, rect)
        self.draw_stars(screen, t)
        index = int(t // CONSTELLATION_SECONDS)
        phase = t % CONSTELLATION_SECONDS
        fade = max(0, (phase - (CONSTELLATION_SECONDS - CONSTELLATION_FADE)) / CONSTELLATION_FADE)
        self.draw_constellation(screen, index, 1 - fade, t)
        if fade:
            self.draw_constellation(screen, index + 1, fade, t)
        screen.blit(self.rays, (0, 0))
        # A soft halo surrounds the crescent.
        screen.blit(self.halo, (0, 0))
        screen.blit(self.moon, (34, 34))
        for image, (x, y) in self.planets:
            screen.blit(image, image.get_rect(center=(x, y)))
