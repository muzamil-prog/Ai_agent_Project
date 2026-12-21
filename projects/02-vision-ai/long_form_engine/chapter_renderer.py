import json
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"

def resolve_path(path):
    path = Path(path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()

def get_video_duration(video_path):
    result = subprocess.run(
        [
            FFPROBE, "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(result.stdout.strip())

def validate_video(video_path):
    video_path = Path(video_path)

    if not video_path.exists() or video_path.stat().st_size == 0:
        return False

    try:
        result = subprocess.run(
            [
                FFPROBE, "-v", "error",
                "-show_entries", "format=duration:stream=codec_type",
                "-of", "json",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(result.stdout)
        duration = float(data["format"]["duration"])
        stream_types = {
            stream.get("codec_type")
            for stream in data.get("streams", [])
        }
        return duration > 0 and {"video", "audio"}.issubset(stream_types)

    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        TypeError,
        json.JSONDecodeError,
    ):
        return False

def render_chapter(
    image_path,
    audio_path,
    output_path,
    width=1920,
    height=1080,
    fps=25,
):
    image_path = resolve_path(image_path)
    audio_path = resolve_path(audio_path)
    output_path = resolve_path(output_path)

    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio not found: {audio_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    if validate_video(output_path):
        print(f"Already rendered and valid: {output_path}")
        return output_path

    temporary_path = output_path.with_name(
        output_path.stem + ".rendering.mp4"
    )
    temporary_path.unlink(missing_ok=True)

    command = [
        FFMPEG, "-y",
        "-hide_banner", "-loglevel", "error",
        "-loop", "1",
        "-framerate", str(fps),
        "-i", str(image_path),
        "-i", str(audio_path),
        "-vf",
        (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
            "format=yuv420p"
        ),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-tune", "stillimage",
        "-r", str(fps),
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(temporary_path),
    ]

    print("Rendering chapter...")
    try:
        subprocess.run(command, check=True)
        if not validate_video(temporary_path):
            raise RuntimeError("Rendered video failed validation")
        temporary_path.replace(output_path)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    duration = get_video_duration(output_path)
    print(f"Chapter rendered: {output_path}")
    print(f"Duration: {duration:.2f} seconds")
    return output_path
