import json
import os
import shutil
from pathlib import Path

import cv2
from dotenv import load_dotenv
from gradio_client import Client, handle_file

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

STORY_FILE = BASE_DIR / "assets/scripts/story.json"
IMAGE_DIR = BASE_DIR / "assets/images/pulid_tests"
OUTPUT_DIR = BASE_DIR / "assets/video/connected_test"

SPACE_ID = "zerogpu-aoti/wan2-2-fp8da-aoti-faster"

START_SCENE = 1
END_SCENE = 6

DURATION_SECONDS = 3.5
STEPS = 6

NEGATIVE_PROMPT = (
    "static image, flicker, jitter, distorted faces, "
    "extra limbs, text, watermark, low quality, "
    "different person, changed glasses, changed beard"
)


def extract_last_frame(video_path, frame_path):
    capture = cv2.VideoCapture(str(video_path))

    if not capture.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    last_frame = None

    while True:
        success, frame = capture.read()
        if not success:
            break
        last_frame = frame

    capture.release()

    if last_frame is None:
        raise RuntimeError(f"No frames found in: {video_path}")

    if not cv2.imwrite(str(frame_path), last_frame):
        raise RuntimeError(f"Could not save frame: {frame_path}")

    print("LAST FRAME SAVED:", frame_path.name)


def generate_clip(client, image_path, prompt, output_path):
    result = client.predict(
        input_image=handle_file(str(image_path)),
        prompt=prompt,
        steps=STEPS,
        negative_prompt=NEGATIVE_PROMPT,
        duration_seconds=DURATION_SECONDS,
        guidance_scale=1,
        guidance_scale_2=1,
        seed=42,
        randomize_seed=True,
        api_name="/generate_video"
    )

    generated = result[0] if isinstance(result, tuple) else result

    if isinstance(generated, dict):
        generated = generated.get("path")

    if not generated:
        raise RuntimeError("Wan 2.2 returned no video.")

    source = Path(generated)

    if not source.exists():
        raise FileNotFoundError(source)

    shutil.copy2(source, output_path)

    if output_path.stat().st_size == 0:
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Generated video is empty.")

    print("SUCCESS:", output_path.name)


def process_scene(client, scene):
    number = scene["scene_number"]

    image_path = IMAGE_DIR / f"scene_{number:02d}_pulid.png"

    if not image_path.exists():
        raise FileNotFoundError(f"PuLID image missing: {image_path}")

    scene_dir = OUTPUT_DIR / f"scene_{number:02d}"
    scene_dir.mkdir(parents=True, exist_ok=True)

    actions = [
        scene["starting_action"],
        scene["main_action"],
        scene["ending_action"]
    ]

    continuity_prompt = (
        "Cinematic photorealistic video. Preserve the identity of "
        "Ayaan from the supplied image: same face, skin tone, "
        "glasses, beard and hairstyle. Keep his beige kurta and "
        "dark-green restoration apron consistent. Preserve the "
        "current scene environment and props. Natural human "
        "movement, realistic physics, smooth camera motion, 24fps. "
        "Perform only this action: "
    )

    current_image = image_path

    print("\n" + "=" * 55)
    print(f"PROCESSING SCENE {number:02d}")
    print("START IMAGE:", image_path.name)
    print("=" * 55)

    for clip_number, action in enumerate(actions, start=1):
        video_path = scene_dir / f"clip_{clip_number:02d}.mp4"
        frame_path = scene_dir / f"clip_{clip_number:02d}_last_frame.png"

        print(f"\n---------- CLIP {clip_number} ----------")
        print("ACTION:", action)

        if video_path.exists() and video_path.stat().st_size > 0:
            print("EXISTING CLIP: PRESERVED")

            if clip_number < 3:
                if not frame_path.exists():
                    extract_last_frame(video_path, frame_path)

                current_image = frame_path

            continue

        prompt = continuity_prompt + action

        generate_clip(
            client,
            current_image,
            prompt,
            video_path
        )

        if clip_number < 3:
            extract_last_frame(video_path, frame_path)
            current_image = frame_path

    print(f"\nSCENE {number:02d} COMPLETED")


def main():
    print("\nVISION AI - CONNECTED SCENE VIDEO GENERATOR")
    print(f"Scenes: {START_SCENE} to {END_SCENE}")
    print("Clips per scene: 3")
    print("Total planned clips: 18")

    if not STORY_FILE.exists():
        raise FileNotFoundError(STORY_FILE)

    story = json.loads(STORY_FILE.read_text(encoding="utf-8"))
    scenes = story["scenes"]

    selected_scenes = [
        scene for scene in scenes
        if START_SCENE <= scene["scene_number"] <= END_SCENE
    ]

    if len(selected_scenes) != END_SCENE - START_SCENE + 1:
        raise RuntimeError("Some requested scenes are missing.")

    for scene in selected_scenes:
        image_path = IMAGE_DIR / (
            f"scene_{scene['scene_number']:02d}_pulid.png"
        )
        if not image_path.exists():
            raise FileNotFoundError(f"Missing image: {image_path}")

    hf_token = os.getenv("HF_TOKEN")

    if not hf_token:
        raise RuntimeError("HF_TOKEN missing from .env")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nConnecting to Wan 2.2...")
    client = Client(SPACE_ID, token=hf_token)

    for scene in selected_scenes:
        process_scene(client, scene)

    print("\n" + "=" * 55)
    print("ALL SIX SCENES PROCESSED")
    print("Planned clips: 18")
    print("Output folder:", OUTPUT_DIR)
    print("=" * 55)


if __name__ == "__main__":
    main()
