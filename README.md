# Love-Lily

A vertical, animated bouquet of ten stargazer lilies drawn from tiny letters. Trailing stems carry several blooms down beside the wrap. Dante Gabriel Rossetti's *Love-Lily* appears beneath the bouquet, one line at a time.

![A frame from the animation](preview.png)

![A simulated cursor movement bends the flowers and leaves a petal trail](interaction_preview.png)

## Share as a web message

The ready-to-share page is `web_share/index.html`. It contains its artwork and animation in one file. The recipient only needs a browser.

1. Open the file locally to preview it, or use `Love-Lily-web.zip` for uploading.
2. Visit [Netlify Drop](https://app.netlify.com/drop) and upload the ZIP or the `web_share` folder.
3. Copy the published `netlify.app` URL and send it in your message.

The published link is accessible to anyone who has it. Upload only the web folder or ZIP. The web edition supports touch and mouse interaction and includes pause and replay controls. It does not include optional song or voice audio.

To change the greeting, edit the welcome text in `web_template.html`, then regenerate the page with `python export_web.py` using the project environment. Update the ZIP if you plan to upload it again.

## Setup

Install Python 3, then run these commands in the project folder.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pygame-ce numpy
.\.venv\Scripts\python.exe lily_bouquet.py
```

**macOS or Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pygame-ce numpy
.venv/bin/python lily_bouquet.py
```

On launch, the program caches bloom frames for a few seconds before playback begins. Resize the window freely. The portrait image keeps its aspect ratio and any extra space is dark.

## Controls

| Key | Action |
| --- | --- |
| Space | Pause or resume |
| R | Replay from the beginning |
| S | Save a full-size `lily_shot.png` beside the script, replacing the previous shot |
| Esc | Quit |

Move the cursor through the portrait to make each flower lean toward it. Each stem bends from the fixed wrap, and the flowers respond at slightly different speeds. Moving also drops pink petals that drift down and fade. When the cursor leaves the portrait, the flowers ease back to rest. Space freezes the animation and the trail, and R resets the flowers and clears the trail.

The poem starts after 3 seconds. Each line lasts 3.3 seconds, with a 1.5-second pause between stanzas. The last line stays on screen until you replay or quit. Record the window with your preferred screen recorder. Screenshots always use the original 540×960 canvas.

## Optional audio

Place `song.mp3` beside `lily_bouquet.py` to play background audio. The animation runs without it or an audio device.

The existing `make_voice.py` can optionally generate spoken lines in `voice/00.mp3` through `voice/23.mp3`. This separate script requires `edge-tts` and an internet connection and sends the poem lines to the voice service. Install and run it only if you want that feature.

```powershell
.\.venv\Scripts\python.exe -m pip install edge-tts
.\.venv\Scripts\python.exe make_voice.py
```

When voice files are present, the program plays each with its line and extends the line if needed. On macOS or Linux, substitute `.venv/bin/python` for the Windows interpreter path.

## Render a still or run tests

```powershell
.\.venv\Scripts\python.exe lily_bouquet.py --snapshot frame.png --time 18.5
.\.venv\Scripts\python.exe -m unittest -v
```

The snapshot command uses the default poem timing and does not play audio. The tests use a headless Pygame display.

## How it works

- NumPy generates points for petals, stems, leaves, paper and ribbon. Points snap to 5×7 cells.
- Each cell uses a cached letter tile from its part's word. Six petal layers and separate stamens and pistils give each lily its shape.
- Bloom frames are prepared before playback. A wind bend lifts and lowers the petals around each flower's centre. A small row shift adds gentle sway.
- [night_sky.py](night_sky.py) draws a cratered gray moon with cool, shaded rays, four planets and three textured nebulae behind the flowers. Stars and pollen drift down.
- Six complex, unlabelled constellation patterns descend with the stars and crossfade every 14 seconds. Their positions are stylised illustrations.
- A faint foreground star stream flows through the lyric area.
- The letter renderer caches glyph tiles and uses NumPy to assemble the grid each frame.
- The lyric renderer slides up to four smaller, left-aligned lines upward and clips the pink highlight to the current line's progress.
- `Interaction` handles the cursor trail and smooth individual flower movement. The second preview uses a simulated cursor path.

The still-image command renders the flowers at rest with no cursor trail. Use **S** in the window to capture an interactive frame.

Edit the constants near the top of `lily_bouquet.py` to adjust flower positions, colours, timing and cursor response. Edit the patterns and sky settings in `night_sky.py` to change the astronomy scene. See [the staged walkthrough](lily_bouquet_guide.md) for the main functions.
