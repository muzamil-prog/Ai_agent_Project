import json
import os
import shutil
from pathlib import Path

from dotenv import load_dotenv
from gradio_client import Client, handle_file


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

STORY_FILE = BASE_DIR / "assets/scripts/story.json"
IMAGE_FILE = BASE_DIR / "assets/images/scene_01.png"
OUTPUT_DIR = BASE_DIR / "assets/video"


def generate_scene_video():
    if not STORY_FILE.exists():
        raise FileNotFoundError("Story JSON not found.")

    if not IMAGE_FILE.exists():
        raise FileNotFoundError("Scene 1 image not found.")

    story = json.loads(STORY_FILE.read_text(encoding="utf-8"))
    scenes = story.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found in story JSON.")

    scene = scenes[0]
    prompt = scene.get("video_prompt")

    if not prompt:
        raise ValueError("Scene 1 video_prompt is missing.")

    hf_token = os.getenv("HF_TOKEN") or None

    print("Connecting to Wan 2.2...")
    client = Client(
        "zerogpu-aoti/wan2-2-fp8da-aoti-faster",
        token=hf_token
    )

    print("Generating actual AI video for Scene 1...")
    print("Duration: 3.5 seconds")
    print("Please wait. Public GPU may have a queue.")

    result = client.predict(
        input_image=handle_file(str(IMAGE_FILE)),
        prompt=prompt,
        steps=6,
        negative_prompt=(
            "static image, flicker, jitter, distorted faces, "
            "extra limbs, text, watermark, low quality"
        ),
        duration_seconds=3.5,
        guidance_scale=1,
        guidance_scale_2=1,
        seed=42,
        randomize_seed=True,
        api_name="/generate_video"
    )

    video_result = result[0] if isinstance(result, tuple) else result

    if isinstance(video_result, dict):
        video_result = video_result.get("path")

    if not video_result:
        raise RuntimeError("Wan 2.2 returned no video file.")

    source = Path(video_result)

    if not source.exists():
        raise FileNotFoundError(
            f"Generated video file not found: {source}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    destination = OUTPUT_DIR / "scene_01.mp4"
    shutil.copy2(source, destination)

    print("\nSUCCESS: Actual AI video generated!")
    print("Saved at:", destination)
    print("File size:", round(destination.stat().st_size / 1024 / 1024, 2), "MB")


if __name__ == "__main__":
    generate_scene_video()
