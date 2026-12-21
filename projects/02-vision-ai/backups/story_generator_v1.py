import json
from pathlib import Path
from core.agent import VisionAgent


class StoryGenerator:

    def __init__(self):
        self.agent = VisionAgent()

    def generate_story(self, topic):
        prompt = f"""
        Create a professional Hollywood-style cinematic story.

        Topic: {topic}

        Return ONLY valid JSON with this structure:

        {{
            "title_english": "English title",
            "title_urdu": "Urdu title",
            "description": "Short story description",
            "language": "English and Urdu",
            "scenes": [
                {{
                    "scene_number": 1,
                    "duration_seconds": 8,
                    "narration_english": "English narration",
                    "narration_urdu": "Urdu narration",
                    "image_prompt": "Detailed cinematic image prompt",
                    "video_prompt": "Detailed motion and camera prompt"
                }}
            ]
        }}

        Create 5 scenes.
        Make the story original, emotional and visually cinematic.
        Return valid JSON only. Do not use Markdown code fences.
        """

        response = self.agent.generate_response(prompt)

        try:
            story = json.loads(response)

            output_file = Path("assets/scripts/story.json")
            output_file.parent.mkdir(parents=True, exist_ok=True)

            output_file.write_text(
                json.dumps(story, ensure_ascii=False, indent=4),
                encoding="utf-8"
            )

            print("Story generated successfully!")
            print("Title:", story["title_english"])
            print("Scenes:", len(story["scenes"]))
            print("Saved:", output_file)

            return story

        except (json.JSONDecodeError, KeyError) as error:
            print("Story format error:", error)
            print("AI response:", response)
            return None


if __name__ == "__main__":
    generator = StoryGenerator()

    generator.generate_story(
        "A mysterious ancient object gives a young man the power to turn objects into digital energy."
    )
