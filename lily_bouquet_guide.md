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

`back_parts()` collects stems, leaves and baby's breath. Flowers go over those layers, followed by the paper and ribbon. `Scene.bouquet_grid()` shifts grid rows slightly to make the top sway. `Scene.draw()` adds the moon, stars and falling pollen.

## 6. Lyrics

`timings()` calculates the start of each line and the pauses between stanzas. `Scene.lyrics()` positions the previous, current and next lines. The current line's pink text is clipped to the elapsed fraction of its duration.

## Try a frame

From the project folder, run the following with your Python interpreter.

```powershell
.\.venv\Scripts\python.exe lily_bouquet.py --snapshot frame.png --time 4
.\.venv\Scripts\python.exe lily_bouquet.py --snapshot frame_open.png --time 9
```

Compare the bud and open flower frames. Change one constant at a time and render again. On macOS or Linux, use `.venv/bin/python`.