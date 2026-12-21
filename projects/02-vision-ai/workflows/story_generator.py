import json
import re
from pathlib import Path

from core.agent import VisionAgent


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_FILE = BASE_DIR / "assets/scripts/story.json"


class StoryGenerator:

    def __init__(self):
        self.agent = VisionAgent()

    def generate_story(self, topic, total_scenes=30, duration_seconds=10):

        if total_scenes < 5 or total_scenes > 50:
            raise ValueError("Scenes must be between 5 and 50.")

        if duration_seconds not in (10, 15):
            raise ValueError("Choose 10 or 15 seconds per scene.")

        total_duration = total_scenes * duration_seconds

        prompt = f"""
You are a professional Hollywood screenplay writer,
cinematic director and AI storyboard designer.

Create a complete, original, emotionally engaging cinematic story.

STORY TOPIC:
{topic}

PROJECT SETTINGS:
- Total scenes: exactly {total_scenes}
- Target duration per scene: {duration_seconds} seconds
- Approximate total duration: {total_duration} seconds
- Language: English and Urdu
- Genre: Cinematic, realistic, emotionally engaging

IMPORTANT STORY RULES:

1. Create one complete story with a beginning, middle and ending.
2. Every scene must logically continue from the previous scene.
3. Keep character faces, age, hairstyle, clothes and body
   appearance consistent in every scene.
4. Keep important objects visually consistent.
5. Keep location, weather, lighting and timeline consistent
   unless the story explicitly changes them.
6. Do not introduce random characters or locations.
7. Every scene must have a clear starting action,
   main action and ending action.
8. Scene ending must create a natural setup for the next scene.
9. Write detailed cinematic image and video prompts.
10. Narration must match the visual action.
11. Make the story suitable for a professional YouTube film.
12. Do not repeat the same action in multiple scenes.

RETURN ONLY VALID JSON.
Do not use Markdown code fences.

Use exactly this structure:

{{
  "title_english": "Story title",
  "title_urdu": "Urdu title",
  "description": "Complete story summary",
  "language": "English and Urdu",
  "genre": "Story genre",
  "target_scene_duration_seconds": {duration_seconds},
  "target_total_duration_seconds": {total_duration},

  "character_reference": [
    {{
      "character_name": "Name",
      "age": "Age",
      "appearance": "Fixed detailed appearance",
      "clothing": "Fixed clothing",
      "personality": "Personality"
    }}
  ],

  "visual_style": "Consistent cinematic visual style",

  "scenes": [
    {{
      "scene_number": 1,
      "duration_seconds": {duration_seconds},
      "location": "Exact location",
      "time_and_weather": "Time and weather",

      "characters_present": ["Character name"],

      "starting_action": "How the scene begins",
      "main_action": "What happens",
      "ending_action": "How the scene ends",

      "continuity_from_previous": "Connection to previous scene",
      "continuity_to_next": "Setup for next scene",

      "camera_direction": "Camera movement and framing",

      "narration_english": "English narration",
      "narration_urdu": "Urdu narration",

      "image_prompt": "Detailed cinematic image prompt",

      "video_prompt": "Detailed realistic motion prompt"
    }}
  ]
}}

Return exactly {total_scenes} scenes.
Return valid JSON only.
"""

        print("\nVISION AI - CINEMATIC STORY ENGINE")
        print("Generating story...")
        print("Scenes:", total_scenes)
        print("Target duration per scene:", duration_seconds, "seconds")
        print("Target total duration:", total_duration, "seconds")

        response = self.agent.generate_response(
             prompt,
             max_tokens=30000
        )

        try:
            # Remove accidental Markdown code fences.
            cleaned = response.strip()
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)

            story = json.loads(cleaned)

            scenes = story.get("scenes", [])

            if len(scenes) != total_scenes:
                raise ValueError(
                    f"Expected {total_scenes} scenes, got {len(scenes)}."
                )

            required_fields = [
                "scene_number",
                "duration_seconds",
                "starting_action",
                "main_action",
                "ending_action",
                "continuity_from_previous",
                "continuity_to_next",
                "image_prompt",
                "video_prompt"
            ]

            for index, scene in enumerate(scenes, start=1):
                missing = [
                    field for field in required_fields
                    if not scene.get(field)
                ]

                if missing:
                    raise ValueError(
                        f"Scene {index} missing fields: {missing}"
                    )

                scene["scene_number"] = index

            OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

            # Save only after validation succeeds.
            OUTPUT_FILE.write_text(
                json.dumps(story, ensure_ascii=False, indent=4),
                encoding="utf-8"
            )

            print("\nSUCCESS: Cinematic story generated!")
            print("Title:", story["title_english"])
            print("Scenes:", len(scenes))
            print("Target duration:", total_duration, "seconds")
            print("Saved:", OUTPUT_FILE)

            return story

        except (json.JSONDecodeError, KeyError, ValueError) as error:
            print("\nSTORY GENERATION ERROR:", error)
            print("Original story file has not been overwritten.")
            print("AI response:")
            print(response)
            return None


if __name__ == "__main__":

    generator = StoryGenerator()

    generator.generate_story(
        topic=(
            "A young museum restorer discovers an ancient black "
            "basalt tablet that can convert physical objects into "
            "living digital light, but every use costs him a memory."
        ),
        total_scenes=30,
        duration_seconds=10
    )
