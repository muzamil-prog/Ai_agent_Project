import json
import shutil
from pathlib import Path

from gradio_client import Client, handle_file

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_FILE = BASE_DIR / "assets/scripts/story.json"
MASTER_FACE = BASE_DIR / "assets/images/references/ayaan_story_face_test.jpg"
SOURCE_DIR = BASE_DIR / "assets/images"
OUTPUT_DIR = BASE_DIR / "assets/images/instantid_tests"

SPACE_ID = "InstantX/InstantID"

def generate_six_scenes():

    story = json.loads(STORY_FILE.read_text(encoding="utf-8"))
    scenes = story.get("scenes", [])[:1]

    if not scenes:
        raise ValueError("No scenes found in story.")

    if not MASTER_FACE.exists():
        raise FileNotFoundError(MASTER_FACE)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nVISION AI - INSTANTID TEST")
    print("Story:", story.get("title_english"))
    print("Scenes:", len(scenes))
    print("Master face:", MASTER_FACE)

    print("\nConnecting to InstantID...")
    client = Client(SPACE_ID)

    successful = 0
    failed = 0

    for scene in scenes:

        number = scene.get("scene_number")
        source_image = SOURCE_DIR / f"scene_{number:02d}.png"
        output_image = OUTPUT_DIR / f"scene_{number:02d}_instantid.png"

        print(f"\n--- Scene {number} ---")

        if output_image.exists():
            print("Already generated. Skipping.")
            successful += 1
            continue

        if not source_image.exists():
            print("Source image missing:", source_image)
            failed += 1
            continue

        prompt = (
            scene["image_prompt"]
            + "\nPreserve the identity of the man in the face reference. "
            "Keep his facial structure, hairstyle, beard, glasses "
            "and skin tone consistent. Follow the scene prompt for "
            "location, background, action, clothing and composition. "
            "Do not copy the face reference background."
        )

        try:
            print("Generating with Ayaan face reference...")
            result = client.predict(
                face_image_path=handle_file(str(MASTER_FACE)),
                pose_image_path=handle_file(str(source_image)),
                prompt=prompt,
                negative_prompt=(
                    "different person, changed face, wrong hairstyle, "
                    "missing glasses, distorted face, extra limbs, "
                    "blurry, low quality, watermark, text"
                ),
                style_name="(No style)",
                num_steps=30,
                identitynet_strength_ratio=0.8,
                adapter_strength_ratio=0.8,
                canny_strength=0.4,
                depth_strength=0.4,
                controlnet_selection=["depth"],
                guidance_scale=5,
                seed=42 + number,
                scheduler="EulerDiscreteScheduler",
            
                enhance_face_region=True,
                api_name="/generate_image"
            )

            generated = result[0]

            if isinstance(generated, list):
                generated = generated[0]

            if isinstance(generated, dict):
                generated = generated.get("path")

            if not generated:
                raise RuntimeError("InstantID returned no image.")

            shutil.copy2(generated, output_image)

            if output_image.stat().st_size == 0:
                output_image.unlink(missing_ok=True)
                raise RuntimeError("Generated image is empty.")

            print("SUCCESS:", output_image)
            successful += 1

        except Exception as error:
            print(f"FAILED Scene {number}: {error}")
            failed += 1

    print("\n========== INSTANTID SUMMARY ==========")
    print("Successful:", successful)
    print("Failed:", failed)
    print("Output:", OUTPUT_DIR)


if __name__ == "__main__":
    generate_six_scenes()
