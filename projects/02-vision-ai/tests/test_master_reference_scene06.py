from pathlib import Path
import json

from services.image_generator import ImageGenerator
from services.character_reference import CharacterReference

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_FILE = BASE_DIR / "assets/scripts/story.json"
MASTER_REFERENCE = BASE_DIR / "assets/images/references/ayaan_master_reference.png"

OUTPUT_FILE = "tests/scene_06_master_reference_test.png"


def main():
    story = json.loads(STORY_FILE.read_text(encoding="utf-8"))

    scene = next(
        item for item in story["scenes"]
        if item.get("scene_number") == 6
    )

    reference = CharacterReference()
    encoded = reference.get_reference_base64()

    print("Master reference loaded.")
    print("Encoded reference length:", len(encoded))

    generator = ImageGenerator()

    prompt = (
        scene["image_prompt"]
        + "\nCharacter identity reference: Ayaan Raza. "
        "Preserve the same face, hairstyle, beard, glasses, "
        "skin tone and clothing from the master reference. "
        "Change the environment, location, pose and camera angle "
        "according to this scene. Do not copy the reference background."
    )

    generator.generate_image(
        prompt=prompt,
        filename=OUTPUT_FILE,
        source_image=MASTER_REFERENCE,
        denoising_strength=0.35
    )


if __name__ == "__main__":
    main()
