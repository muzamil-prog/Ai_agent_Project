
import json
import shutil
from pathlib import Path

from gradio_client import Client, handle_file

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_FILE = BASE_DIR / "assets/scripts/story.json"
FACE_IMAGE = BASE_DIR / "assets/images/references/ayaan_story_face_test.jpg"

OUTPUT_DIR = BASE_DIR / "assets/images/pulid_tests"
OUTPUT_FILE = OUTPUT_DIR / "scene_01_pulid.png"


def main():

    print("\nVISION AI - PULID SCENE 1 TEST")

    if not STORY_FILE.exists():
        raise FileNotFoundError(STORY_FILE)

    if not FACE_IMAGE.exists():
        raise FileNotFoundError(FACE_IMAGE)

    story = json.loads(
        STORY_FILE.read_text(encoding="utf-8")
    )

    scene = story["scenes"][0]

    prompt = (
        scene["image_prompt"]
        + "\nKeep the exact identity of the man in the reference image. "
        + "Preserve his facial structure, eyes, glasses, beard, hairstyle "
        + "and skin tone. Follow the scene prompt for background, pose "
        + "and action. He wears a beige kurta and dark-green restoration apron."
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Connecting to PuLID-FLUX...")

    client = Client("yanze/PuLID-FLUX")

    print("Generating Scene 1...")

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

    shutil.copy2(image_path, OUTPUT_FILE)

    print("\nSUCCESS: Scene 1 generated!")
    print("Used seed:", result[1])
    print("Saved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
