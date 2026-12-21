import json
from pathlib import Path

from services.image_generator import ImageGenerator


STORY_FILE = Path("assets/scripts/story.json")
IMAGE_DIR = Path("assets/images")


def save_story(story):
    STORY_FILE.write_text(
        json.dumps(story, ensure_ascii=False, indent=4),
        encoding="utf-8"
    )


def generate_scene_images():
    if not STORY_FILE.exists():
        raise FileNotFoundError("Story JSON not found.")

    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    story = json.loads(STORY_FILE.read_text(encoding="utf-8"))
    generator = ImageGenerator()

    scenes = story.get("scenes", [])

    print("\nVISION AI - AUTOMATIC SCENE IMAGE GENERATOR")
    print("Story:", story.get("title_english"))
    print("Total scenes:", len(scenes))

    successful = 0
    failed = 0

    for index, scene in enumerate(scenes, start=1):
        scene_number = scene.get("scene_number", index)
        filename = f"scene_{scene_number:02d}.png"
        output_path = IMAGE_DIR / filename

        print(f"\n--- Processing Scene {scene_number} ---")

        if output_path.exists():
            print("Image already exists. Skipping:", output_path)
            scene["image_path"] = str(output_path)
            successful += 1
            continue

        prompt = scene.get("image_prompt")

        if not prompt:
            print("Missing image prompt. Skipping scene.")
            failed += 1
            continue

        try:
            generator.generate_image(
                prompt=prompt,
                filename=filename
            )

            scene["image_path"] = str(output_path)
            save_story(story)

            successful += 1

        except Exception as error:
            print(f"Scene {scene_number} failed: {error}")
            failed += 1

    save_story(story)

    print("\n========== GENERATION SUMMARY ==========")
    print("Successful images:", successful)
    print("Failed scenes:", failed)
    print("Image folder:", IMAGE_DIR)
    print("Updated story:", STORY_FILE)


if __name__ == "__main__":
    generate_scene_images()
