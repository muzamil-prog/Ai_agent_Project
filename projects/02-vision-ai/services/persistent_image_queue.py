import argparse
import base64
import json
from io import BytesIO
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
QUEUE_DIR = ROOT / "output" / "generation_queue"
BASE_URL = "https://aihorde.net/api/v2"

load_dotenv(ROOT / ".env", override=True)


def now():
    return datetime.now(timezone.utc).isoformat()


def get_headers():
    key = os.getenv("AI_HORDE_API_KEY")
    if not key:
        raise RuntimeError("AI_HORDE_API_KEY missing from .env")
    return {
        "apikey": key,
        "Client-Agent": "VISION-AI:1.0:persistent-queue"
    }


def manifest_path(request_id):
    return QUEUE_DIR / f"{request_id}.json"

def request_with_retry(method, url, *, max_attempts=4, **kwargs):
    """Retry temporary network and server errors with exponential backoff."""
    retryable_statuses = {408, 429, 500, 502, 503, 504}

    for attempt in range(max_attempts):
        try:
            response = requests.request(method, url, **kwargs)

            if response.status_code not in retryable_statuses:
                response.raise_for_status()
                return response

            if attempt == max_attempts - 1:
                response.raise_for_status()

            retry_after = response.headers.get("Retry-After")
            try:
                delay = float(retry_after) if retry_after else 2 ** attempt
            except ValueError:
                delay = 2 ** attempt

        except (requests.Timeout, requests.ConnectionError):
            if attempt == max_attempts - 1:
                raise
            delay = 2 ** attempt

        print(
            f"Temporary API failure. "
            f"Retry {attempt + 1}/{max_attempts} in {delay}s"
        )
        time.sleep(min(delay, 30))

    raise RuntimeError("Request retry limit reached.")


def save_manifest(data):
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    path = manifest_path(data["request_id"])
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(path)


def submit(
    prompt, filename, width=576, height=320, steps=10,
    source_image=None, denoising_strength=0.35,
    control_type=None, control_strength=0.7
):
    params = {
        "width": width,
        "height": height,
        "steps": steps,
        "n": 1
    }

    payload = {
        "prompt": prompt,
        "params": params,
        "nsfw": False,
        "censor_nsfw": True,
        "models": ["stable_diffusion"]
    }

    if source_image:
        image_path = Path(source_image)
        if not image_path.is_absolute():
            image_path = ROOT / image_path
        if not image_path.exists():
            raise FileNotFoundError(image_path)

        payload["source_image"] = base64.b64encode(
            image_path.read_bytes()
        ).decode("ascii")
        payload["source_processing"] = "img2img"
        params["denoising_strength"] = denoising_strength

    if control_type:
        params["control_type"] = control_type
        params["control_strength"] = control_strength
        params["image_is_control"] = False

    response = requests.post(
        f"{BASE_URL}/generate/async",
        headers=get_headers(),
        json=payload,
        timeout=60
    )
    response.raise_for_status()

    request_id = response.json()["id"]

    data = {
        "request_id": request_id,
        "provider": "aihorde",
        "filename": filename,
        "status": "submitted",
        "created_at": now(),
        "updated_at": now(),
        "output_path": None,
        "error": None
    }
    save_manifest(data)

    print("Request submitted and saved.")
    print("Request ID:", request_id)
    print("Manifest:", manifest_path(request_id))
    return request_id


def poll(request_id, output_dir):
    path = manifest_path(request_id)

    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
    else:
        data = {
            "request_id": request_id,
            "provider": "aihorde",
            "filename": f"{request_id}.png",
            "status": "tracking_existing_request",
            "created_at": now(),
            "updated_at": now(),
            "output_path": None,
            "error": None
        }

    # Reuse completed output instead of downloading it again.
    if data.get("status") == "completed" and data.get("output_path"):
        completed_path = Path(data["output_path"])

        if completed_path.exists():
            return {
                "request_id": request_id,
                "status": "completed",
                "output_path": str(completed_path),
                "file_size": completed_path.stat().st_size,
            }

    headers = get_headers()

    check = request_with_retry(
        "GET",
        f"{BASE_URL}/generate/check/{request_id}",
        headers=headers,
        timeout=30
    )
    status = check.json()

    print("Request:", request_id)
    print("Queue position:", status.get("queue_position", "N/A"))
    print("Finished:", status.get("done", False))
    print("Faulted:", status.get("faulted", False))

    if status.get("faulted"):
        data["status"] = "failed"
        data["error"] = "AI Horde reported a fault."
        data["updated_at"] = now()
        save_manifest(data)
        raise RuntimeError(data["error"])

    if not status.get("done"):
        data["status"] = "waiting"
        data["updated_at"] = now()
        save_manifest(data)
        print("Still processing. Run poll again later.")
        return {
            "request_id": request_id,
            "status": "waiting",
            "queue_position": status.get("queue_position"),
        }

    result = request_with_retry(
        "GET",
        f"{BASE_URL}/generate/status/{request_id}",
        headers=headers,
        timeout=60
    )

    generations = result.json().get("generations", [])
    if not generations:
        raise RuntimeError("Request finished but no image was returned.")

    image_data = generations[0].get("img")
    if not image_data:
        raise RuntimeError("Image data missing from response.")

    destination = Path(output_dir)
    if not destination.is_absolute():
        destination = ROOT / destination
    destination.mkdir(parents=True, exist_ok=True)

    if image_data.startswith("http"):
        image_response = request_with_retry(
            "GET",
            image_data,
            timeout=90
        )
        image_bytes = image_response.content
    else:
        image_bytes = base64.b64decode(image_data)

    # Detect the real image format instead of trusting the requested extension.
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            actual_format = image.format
    except Exception as exc:
        raise RuntimeError(f"Invalid image returned by provider: {exc}") from exc

    extensions = {
        "PNG": ".png",
        "WEBP": ".webp",
        "JPEG": ".jpg",
        "GIF": ".gif",
    }

    extension = extensions.get(actual_format)
    if not extension:
        raise RuntimeError(f"Unsupported image format: {actual_format}")

    filename = Path(data["filename"]).with_suffix(extension).name
    data["filename"] = filename
    output_path = destination / filename

    output_path.write_bytes(image_bytes)

    data["status"] = "completed"
    data["output_path"] = str(output_path)
    data["updated_at"] = now()
    data["error"] = None
    save_manifest(data)

    print("SUCCESS:", output_path)
    print("File size:", output_path.stat().st_size, "bytes")
    return {
        "request_id": request_id,
        "status": "completed",
        "output_path": str(output_path),
        "file_size": output_path.stat().st_size,
    }


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)

    submit_parser = commands.add_parser("submit")
    submit_parser.add_argument("--prompt", required=True)
    submit_parser.add_argument("--filename", required=True)
    submit_parser.add_argument("--width", type=int, default=576)
    submit_parser.add_argument("--height", type=int, default=320)
    submit_parser.add_argument("--steps", type=int, default=10)

    poll_parser = commands.add_parser("poll")
    poll_parser.add_argument("--request-id", required=True)
    poll_parser.add_argument(
        "--output-dir",
        default="long_form_engine/stories/the_last_signal/visuals"
    )

    args = parser.parse_args()

    if args.command == "submit":
        submit(
            args.prompt,
            args.filename,
            args.width,
            args.height,
            args.steps
        )
    else:
        poll(args.request_id, args.output_dir)


if __name__ == "__main__":
    main()
