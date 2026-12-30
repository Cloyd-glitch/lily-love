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
import night_sky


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

    def test_vector_grid_matches_cached_letter_tiles(self):
        scene = lily.Scene()
        grid = lily.empty_grid()
        canvas = pygame.Surface((lily.W, lily.H))
        canvas.fill((8, 6, 10))
        for part in range(len(lily.WORDS)):
            grid[0][2, part] = (210, 83, 135)
            grid[1][2, part] = part
        scene.draw_grid(canvas, grid)
        for part, word in enumerate(lily.WORDS):
            ch = word[(part + 2 * 3) % len(word)]
            tile = scene.cell(ch, (208, 80, 128))
            actual = canvas.subsurface((part * lily.CW, 2 * lily.CH, lily.CW, lily.CH))
            np.testing.assert_array_equal(pygame.surfarray.array3d(actual),
                                          pygame.surfarray.array3d(tile))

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
        self.assertEqual(lily.canvas_position(rect.center, rect), (270, 480))

    def test_wind_moves_petals_and_keeps_flower_centre(self):
        base = lily.flower_grid(4, 10)
        moved = lily.wind_flower(base, 4, 8.56)
        self.assertFalse(np.array_equal(base[1] == lily.PETAL, moved[1] == lily.PETAL))
        centre = (base[1] >= 0) & (base[1] != lily.PETAL)
        np.testing.assert_array_equal(base[1][centre], moved[1][centre])
        np.testing.assert_array_equal(base[0][centre], moved[0][centre])

    def test_cursor_trail_and_individual_flower_follow(self):
        interaction = lily.Interaction()
        interaction.move((500, 180), True)
        interaction.move((515, 180), True)
        self.assertGreater(len(interaction.petals), 1)
        old_y = interaction.petals[0].y
        interaction.update(.1)
        self.assertTrue(np.all(interaction.flowers[:, 0] > 0))
        self.assertGreater(np.ptp(interaction.flowers[:, 0]), 0)
        self.assertGreater(interaction.petals[0].y, old_y)
        interaction.move((600, 400), False)
        self.assertIsNone(interaction.last_pos)
        interaction.update(4)
        self.assertFalse(interaction.petals)
        np.testing.assert_allclose(interaction.flowers, 0, atol=1e-5)
        interaction.reset()
        self.assertFalse(np.any(interaction.flowers))

    def test_only_flower_heads_and_stems_follow(self):
        scene = lily.Scene()
        motion = np.zeros((len(lily.FLOWERS), 3))
        motion[:, 0] = 25
        motion[:, 2] = .15
        rest, moved = scene.bouquet_grid(10), scene.bouquet_grid(10, motion)
        self.assertFalse(np.array_equal(rest[1], moved[1]))
        # The middle of the paper and bow stay fixed as the side lilies move.
        yy, xx = np.indices(rest[1].shape)
        fixed = ((scene.front_grid[1] == lily.PAPER) | (scene.front_grid[1] == lily.BOW))
        fixed &= (yy * lily.CH > 520) & (xx * lily.CW > 200) & (xx * lily.CW < 340)
        self.assertTrue(np.any(fixed))
        np.testing.assert_array_equal(rest[0][fixed], moved[0][fixed])
        np.testing.assert_array_equal(rest[1][fixed], moved[1][fixed])

    def test_trailing_lilies(self):
        self.assertGreaterEqual(len(lily.FLOWERS), 9)
        self.assertTrue(any(y > 600 for _, y, *_ in lily.FLOWERS[lily.HANGING_START:]))
        self.assertEqual(len(lily.FLOWER_STEMS), len(lily.FLOWERS))

    def test_constellations_crossfade_and_cycle(self):
        sky = lily.NightSky(lily.W, lily.ART_BOTTOM)
        canvas = pygame.Surface((lily.W, lily.H))
        with patch.object(sky, "draw_constellation") as draw:
            sky.draw(canvas, 12)
            self.assertEqual([c.args[1:] for c in draw.call_args_list], [(0, .5, 12), (1, .5, 12)])
            draw.reset_mock()
            sky.draw(canvas, 14)
            self.assertEqual(draw.call_args.args[1:], (1, 1, 14))
        self.assertGreater(len(sky.planets), 1)
        self.assertGreater(len(sky.clouds), 1)
        self.assertGreater(np.max(pygame.surfarray.array_alpha(sky.rays)), 0)
        self.assertNotEqual(sky.constellation_positions(0, 1), sky.constellation_positions(0, 2))
        self.assertTrue(all(len(points) >= 10 for _, points, _ in night_sky.CONSTELLATIONS))

    def test_lyric_stars_move_through_lower_canvas(self):
        sky = lily.NightSky(lily.W, lily.H)
        first, second = (pygame.Surface((lily.W, lily.H)) for _ in range(2))
        first.fill((0, 0, 0))
        second.fill((0, 0, 0))
        sky.draw_lyric_stars(first, 0, lily.ART_BOTTOM)
        sky.draw_lyric_stars(second, 1, lily.ART_BOTTOM)
        a, b = pygame.surfarray.array3d(first), pygame.surfarray.array3d(second)
        self.assertTrue(np.any(a[:, lily.ART_BOTTOM:]))
        self.assertFalse(np.array_equal(a, b))

    def test_four_left_aligned_lyric_lines(self):
        scene = lily.Scene()
        starts, lengths = lily.timings([None] * len(lily.LINES))
        with patch.object(scene, "text") as draw_text:
            scene.lyrics(pygame.Surface((lily.W, lily.H)), 18.5, starts, lengths)
        self.assertEqual(draw_text.call_count, 5)  # four lines and the credit
        self.assertEqual([call.args[2] for call in draw_text.call_args_list[:4]], lily.LINES[3:7])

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
        events = [[pygame.event.Event(pygame.MOUSEMOTION, pos=(100, 100))]] + [
            [pygame.event.Event(pygame.KEYDOWN, key=key)]
            for key in (pygame.K_SPACE, pygame.K_r, pygame.K_s, pygame.K_ESCAPE)
        ]
        move = lily.Interaction.move
        with patch.object(sys, "argv", ["lily_bouquet.py"]), \
             patch.object(lily.Scene, "prepare_blooms"), \
             patch.object(lily, "load_audio", return_value=([None] * 24, None)), \
             patch.object(lily.Interaction, "move", autospec=True, side_effect=move) as moved, \
             patch.object(pygame.event, "get", side_effect=events), \
             patch.object(pygame.image, "save") as save:
            lily.main()
            self.assertEqual(moved.call_count, 1)
            self.assertEqual(save.call_count, 1)


if __name__ == "__main__":
    unittest.main()
