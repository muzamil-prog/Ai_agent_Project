import json
import os
import shutil
from pathlib import Path

from gradio_client import Client, handle_file
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

STORY_FILE = BASE_DIR / "assets/scripts/story.json"
FACE_IMAGE = BASE_DIR / "assets/images/references/ayaan_story_face_test.jpg"
OUTPUT_DIR = BASE_DIR / "assets/images/pulid_tests"

START_SCENE = 2
END_SCENE = 6


def main():

    print("\nVISION AI - PULID BATCH TEST")
    print(f"Scenes: {START_SCENE} to {END_SCENE}")

    if not STORY_FILE.exists():
        raise FileNotFoundError(STORY_FILE)

    if not FACE_IMAGE.exists():
        raise FileNotFoundError(FACE_IMAGE)

    story = json.loads(
        STORY_FILE.read_text(encoding="utf-8")
    )

    scenes = story["scenes"]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nConnecting to PuLID-FLUX...")
    hf_token = os.getenv("HF_TOKEN")
    if not hf_token:
        raise RuntimeError("HF_TOKEN is missing from .env")
    client = Client("yanze/PuLID-FLUX", token=hf_token)

    successful = []
    failed = []

    for scene_number in range(START_SCENE, END_SCENE + 1):

        output_file = OUTPUT_DIR / f"scene_{scene_number:02d}_pulid.png"

        if output_file.exists():
            print(f"\nScene {scene_number}: Already exists. Skipping.")
            continue

        scene = scenes[scene_number - 1]

        prompt = (
            scene["image_prompt"]
            + "\nKeep the exact identity of the man in the reference image. "
            + "Preserve his facial structure, eyes, glasses, beard, hairstyle "
            + "and skin tone. Follow the scene prompt for background, pose "
            + "and action. He wears a beige kurta and dark-green restoration apron."
        )

        print(f"\n--- Generating Scene {scene_number} ---")

        try:
            result = client.predict(
                prompt=prompt,
                id_image=handle_file(str(FACE_IMAGE)),
                start_step=0,
                guidance=4,
                seed="-1",
                true_cfg=1,
                width=896,
                height=1152,
                num_steps=28,
                id_weight=1,
                neg_prompt=(
                    "different person, changed face, missing glasses, "
                    "wrong beard, blurry face, extra limbs, text, watermark"
                ),
                timestep_to_start_cfg=1,
                max_sequence_length=512,
                api_name="/generate_image"
            )

            generated_image = result[0]

            if isinstance(generated_image, dict):
                image_path = generated_image["path"]
            else:
                image_path = generated_image

            shutil.copy2(image_path, output_file)

            successful.append(scene_number)
            print("SUCCESS:", output_file)
            print("Seed:", result[1])

        except Exception as error:
            failed.append(scene_number)
            print("FAILED:", scene_number)
            print("Error:", str(error))

    print("\n========== BATCH SUMMARY ==========")
    print("Successful:", successful)
    print("Failed:", failed)
    print("Output folder:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
