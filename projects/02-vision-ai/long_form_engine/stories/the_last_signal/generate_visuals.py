from pathlib import Path

from services.image_generator import ImageGenerator
from services.image_quality import ImageQualityEvaluator


BASE_DIR = Path(__file__).resolve().parents[3]
OUTPUT_DIR = BASE_DIR / "long_form_engine/stories/the_last_signal/visuals"

OPENING_PROMPT = """
Cinematic photorealistic establishing shot for a high-budget mystery thriller film.
Interior of a cramped, book-lined investigative journalist's studio apartment at
night, viewed from slightly behind and across the room. Rain streaks cover a
grimy window, distant city lights blurred into soft bokeh outside. A desk crowded
with vintage radio receivers, a software-defined radio, tangled cables, notebooks,
railway maps and an audio recorder. A laptop and radio frequency display emit
cold blue light, contrasting with one small warm amber desk lamp. An empty
headphone set rests beside the radio. Moody intimate atmosphere, subtle film grain,
realistic materials, atmospheric shadows, carefully composed cinematic lighting,
cool blue and sodium-orange color palette, detailed production design,
photorealistic, widescreen movie cinematography.
No visible people, no readable text, no logos, no watermark.
"""

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    generator = ImageGenerator()
    image_path = generator.generate_image(
        prompt=OPENING_PROMPT,
        filename="opening_apartment_test.png",
        output_dir=OUTPUT_DIR,
        width=576,
        height=320,
        steps=10
    )

    evaluator = ImageQualityEvaluator()
    report = evaluator.evaluate(image_path)

    print("\nOPENING VISUAL QUALITY REPORT")
    print("=" * 40)
    for key, value in report.items():
        print(f"{key}: {value}")

    print("\nTEST IMAGE:", image_path)


if __name__ == "__main__":
    main()
