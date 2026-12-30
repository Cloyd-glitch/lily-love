# How the bouquet is built

The runnable implementation lives in [lily_bouquet.py](lily_bouquet.py). Use the setup commands in [README.md](README.md) first. The steps below follow the same order as the drawing process.

## 1. Letter cells

`pts()` holds four arrays containing x positions, y positions, colours and part IDs. `write_points()` divides positions by the cell dimensions to find a grid square. `Scene.draw_grid()` chooses a letter from the part's word and reuses its cached tile.

The tiles are 5×7 pixels. Their letter shapes are small 3×5 patterns in `GLYPHS`.

## 2. One petal

The arrays `U` and `V` describe a surface. `U` runs from the base to the tip and `V` runs across the width. In `petal()`, a sine curve tapers the ends and the angle changes near the tip to curl it. `petal_colors()` adds the cream edge, pink centre, green throat and dark spots.

## 3. One lily

`flower()` places six petals around the centre, with the three narrow petals behind the wide ones. Curved lines form the six stamens. A longer line forms the pistil. Each layer is drawn over the previous one.

## 4. Blooming

Each flower has a delay in `FLOWERS`. The `ease()` function slows the opening at both ends. `Scene.prepare_blooms()` saves the grid for each step before playback begins, which keeps the animation responsive.

## 5. Bouquet and atmosphere

`back_parts()` collects the fixed leaves and baby's breath. Flowers go over those layers, followed by the paper and ribbon. The trailing lilies are drawn in front of the wrap. `curved_stem()` bends their stems around it. `wind_flower()` bends each flower's petals up and down around its centre. `Scene.bouquet_grid()` also shifts grid rows slightly to make the top sway.

`NightSky` in [night_sky.py](night_sky.py) draws the textured gray moon, shaded rays, planets, nebulae and falling stars. The unlabelled constellation patterns descend with the stars and crossfade on a timer. Their coordinates are stylised for the portrait canvas.

## 6. Lyrics

`timings()` calculates the start of each line and the pauses between stanzas. `Scene.lyrics()` positions up to four lines along the left margin. The current line's pink text is clipped to the elapsed fraction of its duration. A faint stream of stars passes through the lyric area.

## 7. Cursor interaction

`Interaction.move()` records the cursor position and emits small petals along its path. `Interaction.update()` eases each flower toward the cursor. `move_flower()` shifts and tilts each head, while `bend_stem()` keeps its base tied to the wrap.

## Try a frame

From the project folder, run the following with your Python interpreter.

```powershell
.\.venv\Scripts\python.exe lily_bouquet.py --snapshot frame.png --time 4
.\.venv\Scripts\python.exe lily_bouquet.py --snapshot frame_open.png --time 9
```

Compare the bud and open flower frames. Change one constant at a time and render again. On macOS or Linux, use `.venv/bin/python`.
