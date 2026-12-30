"""Run with python -m unittest -v. Uses a headless display."""
import os
import sys
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame
import lily_bouquet as lily


class BouquetTests(unittest.TestCase):
    def setUp(self):
        pygame.init()

    def tearDown(self):
        pygame.quit()

    def test_words_and_grid(self):
        self.assertEqual(lily.WORDS, ["lily", "petal", "pollen", "stem", "leaf", "paper", "bow"])
        self.assertTrue(set("".join(lily.WORDS)) <= set(lily.GLYPHS))
        points = lily.pts(np.array([1, -1, 540]), np.array([2, 2, 2]), (200, 80, 120), lily.PETAL)
        colors, parts = lily.point_grid(points)
        self.assertEqual(parts[0, 0], lily.PETAL)
        self.assertEqual(np.count_nonzero(parts >= 0), 1)
        self.assertEqual(tuple(colors[0, 0]), (200, 80, 120))

    def test_flower_layers(self):
        layers = lily.flower(4, 10)
        self.assertEqual(sum(int(p[3][0]) == lily.PETAL for p in layers), 6)
        self.assertEqual(sum(int(p[3][0]) == lily.ANTHER for p in layers), 6)
        self.assertTrue(all(int(p[3][0]) == lily.STAMEN for p in layers[6:18:2]))
        self.assertTrue(all(int(p[3][0]) == lily.LILY for p in layers[18:]))

    def test_timing_and_stanza_pauses(self):
        starts, lengths = lily.timings([None] * len(lily.LINES))
        self.assertEqual(len(lily.LINES), 24)
        self.assertEqual(starts[0], 3)
        self.assertAlmostEqual(starts[8] - starts[7] - lengths[7], 1.5)
        self.assertAlmostEqual(starts[16] - starts[15] - lengths[15], 1.5)
        self.assertEqual(lily.LINES[9], "Within the mind of Love-Lily,")
        self.assertEqual(lily.LINES[17], "Kisses and words of Love-Lily,—")
        self.assertAlmostEqual(starts[-1] + lengths[-1], 85.2)

    def test_viewport_preserves_portrait(self):
        rect = lily.viewport((800, 600))
        self.assertEqual(rect.height, 600)
        self.assertAlmostEqual(rect.width / rect.height, lily.W / lily.H, places=2)
        self.assertEqual(rect.center, (400, 300))

    def test_audio_device_failure(self):
        with patch.object(pygame.mixer, "get_init", return_value=None), \
             patch.object(pygame.mixer, "init", side_effect=pygame.error("no device")):
            voices, song = lily.load_audio(lily.Path("."))
        self.assertFalse(any(voices))
        self.assertIsNone(song)

    def test_render_and_cached_blooms(self):
        with patch.object(lily, "BLOOM_STEPS", 2):
            scene = lily.Scene()
            scene.prepare_blooms()
            grid = scene.bouquet_grid(10)
            self.assertEqual(grid[1].shape, (lily.GH, lily.GW))
            self.assertTrue(np.any(grid[1] == lily.PETAL))
            canvas = pygame.Surface((lily.W, lily.H))
            starts, lengths = lily.timings([None] * len(lily.LINES))
            lily.render_frame(scene, canvas, 18.5, starts, lengths)
            self.assertNotEqual(canvas.get_at((70, 70))[:3], (8, 6, 10))
            self.assertEqual(canvas.get_size(), (540, 960))

    def test_controls_in_headless_window(self):
        events = [
            [pygame.event.Event(pygame.KEYDOWN, key=key)]
            for key in (pygame.K_SPACE, pygame.K_r, pygame.K_s, pygame.K_ESCAPE)
        ]
        with patch.object(sys, "argv", ["lily_bouquet.py"]), \
             patch.object(lily.Scene, "prepare_blooms"), \
             patch.object(lily, "load_audio", return_value=([None] * 24, None)), \
             patch.object(pygame.event, "get", side_effect=events), \
             patch.object(pygame.image, "save") as save:
            lily.main()
            self.assertEqual(save.call_count, 1)


if __name__ == "__main__":
    unittest.main()
