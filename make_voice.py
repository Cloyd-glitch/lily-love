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


if __name__ == "__main__":
    asyncio.run(main())
