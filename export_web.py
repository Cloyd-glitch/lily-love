"""Export a self-contained, browser-ready Love-Lily message."""
import argparse
import base64
import io
import json
from pathlib import Path

import pygame

import lily_bouquet as lily
from night_sky import CONSTELLATIONS


FRAMES, COLUMNS = 37, 7
ROOT = Path(__file__).resolve().parent


def png_url(surface):
    buffer = io.BytesIO()
    pygame.image.save(surface, buffer, "image.png")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def grid_surface(scene, grid):
    surface = pygame.Surface((lily.W, lily.ART_BOTTOM), pygame.SRCALPHA)
    scene.draw_grid(surface, grid)
    return surface


def flower_atlas(scene, index):
    delay = lily.FLOWERS[index][4]
    grids = [lily.flower_grid(index, delay + lily.BLOOM_SECONDS * n / (FRAMES - 1))
             for n in range(FRAMES)]
    # Every frame uses the same rectangle so its centre stays in place.
    bounds = pygame.Rect(0, 0, 0, 0)
    for _, parts in grids:
        ys, xs = (parts >= 0).nonzero()
        rect = pygame.Rect(int(xs.min()) * lily.CW, int(ys.min()) * lily.CH,
                           (int(xs.max()) - int(xs.min()) + 1) * lily.CW,
                           (int(ys.max()) - int(ys.min()) + 1) * lily.CH)
        bounds = bounds.union(rect) if bounds.w else rect
    rows = (FRAMES + COLUMNS - 1) // COLUMNS
    atlas = pygame.Surface((bounds.w * COLUMNS, bounds.h * rows), pygame.SRCALPHA)
    for n, grid in enumerate(grids):
        frame = grid_surface(scene, grid).subsurface(bounds)
        atlas.blit(frame, ((n % COLUMNS) * bounds.w, (n // COLUMNS) * bounds.h))
    return {"rect": list(bounds), "image": png_url(atlas)}


def export(destination):
    pygame.font.init()
    scene = lily.Scene()
    sky = scene.sky
    background = pygame.Surface((lily.W, lily.H))
    background.fill((8, 6, 10))
    for cloud, rect in sky.clouds:
        background.blit(cloud, rect)
    objects = pygame.Surface((lily.W, lily.H), pygame.SRCALPHA)
    objects.blit(sky.rays, (0, 0))
    objects.blit(sky.halo, (0, 0))
    objects.blit(sky.moon, (34, 34))
    for image, pos in sky.planets:
        objects.blit(image, image.get_rect(center=pos))

    starts, lengths = lily.timings([None] * len(lily.LINES))
    data = {
        "width": lily.W, "height": lily.H, "artBottom": lily.ART_BOTTOM,
        "flowers": lily.FLOWERS, "hangingStart": lily.HANGING_START,
        "controls": lily.TRAIL_CONTROLS, "tie": lily.TIE,
        "frames": FRAMES, "columns": COLUMNS, "words": lily.WORDS,
        "glyphs": lily.GLYPHS, "constellations": CONSTELLATIONS,
        "constellationSeconds": 14, "constellationFade": 4,
        "lines": lily.LINES, "starts": starts, "lengths": lengths,
        "background": png_url(background), "objects": png_url(objects),
        "back": png_url(grid_surface(scene, scene.back_grid)),
        "front": png_url(grid_surface(scene, scene.front_grid)),
        "atlases": [flower_atlas(scene, i) for i in range(len(lily.FLOWERS))],
    }
    template = (ROOT / "web_template.html").read_text(encoding="utf-8")
    html = template.replace("/*__LILY_DATA__*/", json.dumps(data, separators=(",", ":")))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(html, encoding="utf-8")
    pygame.quit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "web_share" / "index.html")
    export(parser.parse_args().output)
