
import json
import os
import shutil
import time
from pathlib import Path

from dotenv import load_dotenv
from gradio_client import Client, handle_file


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

STORY_FILE = BASE_DIR / "assets/scripts/story.json"
IMAGE_DIR = BASE_DIR / "assets/images"
VIDEO_DIR = BASE_DIR / "assets/video"

SPACE_ID = "zerogpu-aoti/wan2-2-fp8da-aoti-faster"

DURATION_SECONDS = 3.5
MAX_STEPS = 6


def generate_all_videos():

    if not STORY_FILE.exists():
        raise FileNotFoundError("Story JSON not found.")

    story = json.loads(
        STORY_FILE.read_text(encoding="utf-8")
    )

    scenes = story.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found in story JSON.")

    VIDEO_DIR.mkdir(parents=True, exist_ok=True)

    hf_token = os.getenv("HF_TOKEN") or None

    print("\nVISION AI - AUTOMATIC VIDEO GENERATOR")
    print("Story:", story.get("title_english"))
    print("Total scenes:", len(scenes))
    print("Clip duration:", DURATION_SECONDS, "seconds")

    print("\nConnecting to Wan 2.2...")

    client = Client(
        SPACE_ID,
        token=hf_token
    )

    successful = 0
    failed = 0
    skipped = 0

    for index, scene in enumerate(scenes[:3], start=1):

        number = scene.get("scene_number", index)

        image_path = IMAGE_DIR / f"scene_{number:02d}.png"
        video_path = VIDEO_DIR / f"scene_{number:02d}.mp4"

        print(f"\n--- Processing Scene {number} ---")

        if video_path.exists() and video_path.stat().st_size > 0:
            print("Existing video found. Skipping.")
            skipped += 1
            continue

        if not image_path.exists():
            print("Scene image missing:", image_path)
            failed += 1
            continue

        prompt = scene.get("video_prompt", "").strip()

        if not prompt:
            print("Video prompt missing.")
            failed += 1
            continue

        try:
            print("Submitting scene to Wan 2.2...")
            print("Generating actual AI video...")

            result = client.predict(
                input_image=handle_file(str(image_path)),
                prompt=prompt,
                steps=MAX_STEPS,
                negative_prompt=(
                    "static image, flicker, jitter, distorted faces, "
                    "extra limbs, text, watermark, low quality"
                ),
                duration_seconds=DURATION_SECONDS,
                guidance_scale=1,
                guidance_scale_2=1,
                seed=42 + number,
                randomize_seed=True,
                api_name="/generate_video"
            )

            generated = (
                result[0]
                if isinstance(result, tuple)
                else result
            )

            if isinstance(generated, dict):
                generated = generated.get("path")

            if not generated:
                raise RuntimeError(
                    "Wan 2.2 returned no video file."
                )

            source = Path(generated)

            if not source.exists():
                raise FileNotFoundError(
                    f"Generated video not found: {source}"
                )

            shutil.copy2(source, video_path)

            if video_path.stat().st_size == 0:
                video_path.unlink(missing_ok=True)
                raise RuntimeError("Generated video is empty.")

            print("SUCCESS:", video_path)
            successful += 1

        except Exception as error:
            print(f"FAILED Scene {number}: {error}")
            failed += 1

            error_text = str(error).lower()

            if any(word in error_text for word in (
                "exceeded",
                "quota",
                "zerogpu",
                "rate limit"
            )):
                print(
                    "\nProvider limit detected. "
                    "Stopping to avoid wasting further requests."
                )
                break

        time.sleep(2)

    print("\n========== VIDEO GENERATION SUMMARY ==========")
    print("New successful videos:", successful)
    print("Failed scenes:", failed)
    print("Already existing/skipped:", skipped)
    print("Video folder:", VIDEO_DIR)


if __name__ == "__main__":
    generate_all_videos()
