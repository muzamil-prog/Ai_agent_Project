import asyncio
import json
from pathlib import Path

import edge_tts
from mutagen.mp3 import MP3

BASE_DIR = Path(__file__).resolve().parent.parent
STORY_FILE = BASE_DIR / "assets/scripts/story.json"
OUTPUT_DIR = BASE_DIR / "assets/audio"

SCENES_TO_GENERATE = 6

VOICES = {
    "english": "en-US-GuyNeural",
    "urdu": "ur-PK-AsadNeural",
}


async def generate_audio(text, voice, output_path):
    if not text or not text.strip():
        raise ValueError(f"Empty narration: {output_path.name}")

    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate="-5%",
        volume="+0%",
        pitch="+0Hz",
    )

    await communicate.save(str(output_path))


def report_audio(path):
    audio = MP3(path)
    duration = audio.info.length

    print(f"FILE: {path.name}")
    print(f"DURATION: {duration:.2f} seconds")
    print(f"SIZE: {path.stat().st_size:,} bytes")


async def main():
    print("\nVISION AI - BILINGUAL VOICE GENERATOR")
    print(f"Scenes: {SCENES_TO_GENERATE}")

    story = json.loads(STORY_FILE.read_text(encoding="utf-8"))
    scenes = story["scenes"][:SCENES_TO_GENERATE]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for scene in scenes:
        number = scene["scene_number"]
        print(f"\n========== SCENE {number:02d} ==========")

        for language, voice in VOICES.items():
            text = scene.get(f"narration_{language}", "").strip()
            output_path = OUTPUT_DIR / f"scene_{number:02d}_{language}.mp3"

            if output_path.exists() and output_path.stat().st_size > 0:
                print(f"\nEXISTING: {output_path.name} (preserved)")
                report_audio(output_path)
                continue

            print(f"\nGenerating {language.upper()} voice...")
            await generate_audio(text, voice, output_path)

            if not output_path.exists() or output_path.stat().st_size == 0:
                raise RuntimeError(f"Audio generation failed: {output_path}")

            report_audio(output_path)

    print("\n========== VOICE GENERATION COMPLETE ==========")
    print("English and Urdu audio checked for all six scenes.")


if __name__ == "__main__":
    asyncio.run(main())
