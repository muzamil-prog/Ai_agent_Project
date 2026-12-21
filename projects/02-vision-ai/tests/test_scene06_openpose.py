import base64
import json
from pathlib import Path

from services.image_generator import ImageGenerator

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_FILE = BASE_DIR / "assets/scripts/story.json"
SOURCE_IMAGE = BASE_DIR / "assets/images/scene_06.png"
OUTPUT_FILE = "tests/scene_06_openpose_test.png"


def main():
    story = json.loads(STORY_FILE.read_text(encoding="utf-8"))

    scene = next(
        item for item in story["scenes"]
        if item.get("scene_number") == 6
    )

    if not SOURCE_IMAGE.exists():
        raise FileNotFoundError(SOURCE_IMAGE)

    image_base64 = base64.b64encode(
        SOURCE_IMAGE.read_bytes()
    ).decode("ascii")

    prompt = (
        scene["image_prompt"]
        + "\nPreserve the body pose and composition guided by OpenPose. "
        "Keep Ayaan's described facial features, hairstyle, beard, "
        "glasses, skin tone and clothing. "
        "Follow the scene prompt for the environment and background. "
        "Do not copy the original background."
    )

    generator = ImageGenerator()

    print("VISION AI - SCENE 6 OPENPOSE TEST")
    print("Control type: openpose")
    print("Source image:", SOURCE_IMAGE)
    print("Output:", OUTPUT_FILE)

    generator.generate_image(
        prompt=prompt,
        filename=OUTPUT_FILE,
        source_image=SOURCE_IMAGE,
        denoising_strength=0.65,
        control_type="openpose",
        control_strength=0.7
    )


if __name__ == "__main__":
    main()
