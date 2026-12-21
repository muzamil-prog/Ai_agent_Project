import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts
from mutagen.mp3 import MP3

BASE = Path(__file__).resolve().parent
SCRIPT = BASE / "scripts" / "screenplay_english.json"
AUDIO_DIR = BASE / "audio"
SEGMENT_DIR = AUDIO_DIR / "segments"

VOICE = "en-US-GuyNeural"
RATE = "-5%"


async def generate_segment(text, output):
    communicate = edge_tts.Communicate(
        text=text,
        voice=VOICE,
        rate=RATE,
        volume="+0%",
        pitch="+0Hz",
    )
    await communicate.save(str(output))


async def main():
    data = json.loads(SCRIPT.read_text(encoding="utf-8"))
    sections = data["sections"]

    SEGMENT_DIR.mkdir(parents=True, exist_ok=True)

    generated = []

    print("THE LAST SIGNAL - NARRATION GENERATION")
    print("Voice:", VOICE)
    print("Sections:", len(sections))

    for index, section in enumerate(sections, start=1):
        text = section["narration"].strip()

        if not text:
            raise ValueError(f"Empty narration: {section['id']}")

        output = SEGMENT_DIR / f"section_{index:02d}.mp3"

        if not output.exists() or output.stat().st_size == 0:
            print(f"\nGenerating {index}/{len(sections)}: {section['title']}")
            await generate_segment(text, output)
        else:
            print(f"\nReusing existing audio: {output.name}")

        audio = MP3(output)
        duration = audio.info.length

        if duration <= 0:
            raise RuntimeError(f"Invalid audio: {output}")

        print(f"Duration: {duration:.2f} seconds")
        generated.append((output, duration))

    # Create a single continuous narration file.
    concat_file = AUDIO_DIR / "narration_concat.txt"

    lines = []
    for path, _ in generated:
        escaped = str(path.resolve()).replace("'", "'\\''")
        lines.append(f"file '{escaped}'")

    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    final_audio = AUDIO_DIR / "the_last_signal_english.mp3"

    command = [
        "ffmpeg", "-y",
        "-hide_banner", "-loglevel", "error",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c:a", "libmp3lame",
        "-q:a", "2",
        str(final_audio),
    ]

    print("\nCreating one continuous narration file...")
    subprocess.run(command, check=True)

    final_duration = MP3(final_audio).info.length
    total_words = sum(
        len(section["narration"].split())
        for section in sections
    )

    print("\n========== NARRATION COMPLETE ==========")
    print("Output:", final_audio)
    print("Words:", total_words)
    print("Actual audio duration:", round(final_duration, 2), "seconds")
    print("Actual minutes:", round(final_duration / 60, 2))


if __name__ == "__main__":
    asyncio.run(main())
