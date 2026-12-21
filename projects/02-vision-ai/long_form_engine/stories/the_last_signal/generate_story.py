import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[3]
PROJECT = Path(__file__).resolve().parent

load_dotenv(ROOT / ".env")

api_key = os.getenv("OPENROUTER_API_KEY")
model = os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-v4.1-flash")
base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

if not api_key:
    raise RuntimeError("OPENROUTER_API_KEY is missing from project .env")

client = OpenAI(api_key=api_key, base_url=base_url)

story = json.loads((PROJECT / "story.json").read_text(encoding="utf-8"))

prompt = f"""
Write a complete original cinematic mystery thriller screenplay.

TITLE: THE LAST SIGNAL

PREMISE:
{story['premise']}

MAIN CHARACTER:
{json.dumps(story['main_character'], ensure_ascii=False)}

STORY STRUCTURE:
{json.dumps(story['story_sections'], ensure_ascii=False)}

REQUIREMENTS:
- Total narration target: approximately 3,600-4,000 English words.
- Target finished runtime: 30 minutes.
- Write cinematic narration, not a short summary.
- Build suspense gradually with believable character decisions.
- Include dialogue, clues, red herrings and emotional stakes.
- Every section must advance the central mystery.
- The final revelation must be surprising but logically supported by earlier clues.
- Maintain character, location and timeline continuity.
- Do not repeat paragraphs to increase runtime.
- Do not claim the story is 30 minutes unless its actual narration duration supports that.

Return ONLY valid JSON in this structure:
{{
  "title": "THE LAST SIGNAL",
  "language": "english",
  "target_duration_seconds": 1800,
  "sections": [
    {{
      "id": "section_01",
      "title": "The Mysterious Transmission",
      "narration": "Complete narrated screenplay...",
      "visual_direction": "Detailed cinematic visual direction...",
      "sound_design": "Atmospheric sound design...",
      "duration_target_seconds": 240
    }}
  ]
}}

Include all six sections. Write the complete narration for each section.
"""

print("Generating THE LAST SIGNAL screenplay...")
print("Model:", model)

response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "system",
            "content": "You are an expert cinematic mystery screenwriter. Return valid JSON only."
        },
        {"role": "user", "content": prompt}
    ],
    temperature=0.8,
)

content = response.choices[0].message.content.strip()

if content.startswith("```"):
    content = content.split("\n", 1)[1].rsplit("```", 1)[0]

data = json.loads(content)

if len(data.get("sections", [])) != 6:
    raise ValueError("Expected exactly six story sections")

total_words = sum(
    len(section.get("narration", "").split())
    for section in data["sections"]
)

if total_words < 2500:
    raise ValueError(
        f"Screenplay too short: {total_words} words. Do not treat it as 30 minutes."
    )

output = PROJECT / "scripts" / "screenplay_english.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(
    json.dumps(data, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\nSCREENPLAY GENERATED")
print("Output:", output)
print("Sections:", len(data["sections"]))
print("Narration words:", total_words)
print("Estimated runtime at 130 WPM:", round(total_words / 130, 2), "minutes")
