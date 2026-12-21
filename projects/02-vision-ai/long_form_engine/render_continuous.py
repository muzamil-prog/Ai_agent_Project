import argparse
import json
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
FPS = 24
WIDTH = 1280
HEIGHT = 720
TRANSITION = 1.0

def probe_duration(path):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path)
        ],
        capture_output=True,
        text=True,
        check=True
    )
    return float(result.stdout.strip())

def render(timeline_path, audio_path, output_path, preview_seconds=None):
    timeline_path = Path(timeline_path)
    audio_path = Path(audio_path)
    output_path = Path(output_path)

    if not timeline_path.is_absolute():
        timeline_path = BASE_DIR / timeline_path
    if not audio_path.is_absolute():
        audio_path = BASE_DIR / audio_path
    if not output_path.is_absolute():
        output_path = BASE_DIR / output_path

    if not timeline_path.exists():
        raise FileNotFoundError(timeline_path)
    if not audio_path.exists():
        raise FileNotFoundError(audio_path)

    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    shots = timeline.get("shots", [])

    if not shots:
        raise ValueError("Timeline has no visual shots.")

    audio_duration = probe_duration(audio_path)
    print(f"Audio duration: {audio_duration:.2f} seconds")

    if preview_seconds:
        total_duration = min(float(preview_seconds), audio_duration)
    else:
        total_duration = audio_duration

    durations = [float(shot["duration"]) for shot in shots]

    if preview_seconds:
        remaining = total_duration
        selected = []
        for shot, duration in zip(shots, durations):
            if remaining <= 0:
                break
            used = min(duration, remaining)
            selected.append((shot, used))
            remaining -= used
        shots = [item[0] for item in selected]
        durations = [item[1] for item in selected]
    else:
        timeline_duration = sum(durations)
        if abs(timeline_duration - audio_duration) > 2:
            raise ValueError(
                f"Timeline is {timeline_duration:.2f}s but audio is "
                f"{audio_duration:.2f}s. Adjust timeline durations."
            )

    if len(shots) > 1 and min(durations) <= TRANSITION:
        raise ValueError("Each shot must be longer than the transition.")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    command = ["ffmpeg", "-y"]
    image_paths = []

    for index, shot in enumerate(shots):
        image_path = Path(shot["image"])
        if not image_path.is_absolute():
            image_path = BASE_DIR / image_path
        if not image_path.exists():
            raise FileNotFoundError(image_path)

        image_paths.append(image_path)
        command += [
            "-loop", "1",
            "-framerate", str(FPS),
            "-t", str(durations[index]),
            "-i", str(image_path)
        ]

    audio_index = len(shots)
    command += ["-i", str(audio_path)]

    filters = []

    for index, duration in enumerate(durations):
        frames = max(1, round(duration * FPS))
        filters.append(
            f"[{index}:v]"
            f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},"
            f"zoompan=z='min(zoom+0.0005,1.08)':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d=1:s={WIDTH}x{HEIGHT}:fps={FPS},"
            f"trim=duration={duration},"
            f"setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB"
            f"[v{index}]"
        )

    if len(shots) == 1:
        video_label = "[v0]"
    else:
        previous = "v0"
        elapsed = durations[0]

        for index in range(1, len(shots)):
            current = f"mix{index}"
            offset = elapsed - TRANSITION
            filters.append(
                f"[{previous}][v{index}]"
                f"xfade=transition=fade:duration={TRANSITION}:"
                f"offset={offset:.3f}[{current}]"
            )
            previous = current
            elapsed += durations[index] - TRANSITION

        video_label = f"[{previous}]"

    filters.append(
        f"{video_label}trim=duration={total_duration},"
        f"setpts=PTS-STARTPTS[vout]"
    )

    command += [
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        "-map", f"{audio_index}:a",
        "-t", str(total_duration),
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_path)
    ]

    print(f"Visual shots: {len(shots)}")
    print(f"Rendering duration: {total_duration:.2f} seconds")
    print(f"Output: {output_path}")

    subprocess.run(command, check=True)
    print("\nRENDER COMPLETED")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeline", required=True)
    parser.add_argument("--audio", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--preview-seconds", type=float)
    args = parser.parse_args()

    render(
        args.timeline,
        args.audio,
        args.output,
        args.preview_seconds
    )
