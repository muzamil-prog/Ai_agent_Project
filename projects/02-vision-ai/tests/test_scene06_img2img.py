
import os
import time
import base64
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

API_URL = "https://aihorde.net/api/v2"
IMAGE_PATH = BASE_DIR / "assets/images/scene_06.png"
OUTPUT_DIR = BASE_DIR / "assets/images/tests"
OUTPUT_PATH = OUTPUT_DIR / "scene_06_img2img_test.png"


def generate_test():
    api_key = os.getenv("AI_HORDE_API_KEY")
    if not api_key:
        raise ValueError("AI_HORDE_API_KEY missing.")

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(IMAGE_PATH)

    headers = {
        "apikey": api_key,
        "Client-Agent": "VISION-AI:1.0:character-test"
    }

    image_base64 = base64.b64encode(
        IMAGE_PATH.read_bytes()
    ).decode("utf-8")

    payload = {
        "prompt": (
            "Preserve the exact same character identity as the input image. "
            "Same face, hairstyle, beard, glasses, body proportions and "
            "clothing. Ayaan Raza, a Pakistani museum restorer. "
            "Photorealistic cinematic realism."
        ),
        "params": {
            "width": 512,
            "height": 512,
            "steps": 25,
            "n": 1,
            "denoising_strength": 0.35
        },
        "source_image": image_base64,
        "source_processing": "img2img",
        "models": ["stable_diffusion"],
        "nsfw": False,
        "censor_nsfw": True
    }

    print("Generating Scene 6 img2img test...")

    response = requests.post(
        f"{API_URL}/generate/async",
        headers=headers,
        json=payload,
        timeout=60
    )
    response.raise_for_status()

    request_id = response.json()["id"]
    print("Request ID:", request_id)

    for attempt in range(120):
        r = requests.get(
            f"{API_URL}/generate/check/{request_id}",
            headers=headers,
            timeout=30
        )
        r.raise_for_status()
        status = r.json()

        print(
            f"Waiting {attempt + 1}/120 | "
            f"Queue: {status.get('queue_position')}"
        )

        if status.get("faulted"):
            raise RuntimeError("AI Horde generation failed.")

        if status.get("done"):
            break

        time.sleep(5)
    else:
        raise TimeoutError("Generation timed out.")

    r = requests.get(
        f"{API_URL}/generate/status/{request_id}",
        headers=headers,
        timeout=60
    )
    r.raise_for_status()

    generations = r.json().get("generations", [])
    if not generations:
        raise RuntimeError("No image returned.")

    image_data = generations[0].get("img")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if image_data.startswith("http"):
        image_response = requests.get(image_data, timeout=60)
        image_response.raise_for_status()
        OUTPUT_PATH.write_bytes(image_response.content)
    else:
        OUTPUT_PATH.write_bytes(base64.b64decode(image_data))

    print("\nSUCCESS!")
    print("Saved:", OUTPUT_PATH)


if __name__ == "__main__":
    generate_test()
