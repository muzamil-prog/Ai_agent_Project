import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
JOBS_DIR = PROJECT_ROOT / "output" / "long" / "jobs"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def safe_job_id(value):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", value):
        raise ValueError("Job ID may only contain letters, numbers, _ and -")
    return value


def job_path(job_id):
    job_id = safe_job_id(job_id)
    return JOBS_DIR / job_id / "job.json"


def save_manifest(manifest):
    path = job_path(manifest["job_id"])
    path.parent.mkdir(parents=True, exist_ok=True)

    manifest["updated_at"] = utc_now()

    temporary_path = path.with_suffix(".tmp")
    temporary_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temporary_path.replace(path)

    return path


def create_job(title, chapters, job_id=None):
    if not title.strip():
        raise ValueError("Job title cannot be empty")

    if not chapters:
        raise ValueError("At least one chapter is required")

    job_id = safe_job_id(job_id or uuid.uuid4().hex[:12])

    chapter_records = []
    seen_ids = set()

    for index, chapter in enumerate(chapters, start=1):
        chapter_id = str(chapter.get("id", f"chapter_{index:02d}"))

        if not re.fullmatch(r"[a-zA-Z0-9_-]+", chapter_id):
            raise ValueError(f"Invalid chapter ID: {chapter_id}")

        if chapter_id in seen_ids:
            raise ValueError(f"Duplicate chapter ID: {chapter_id}")

        seen_ids.add(chapter_id)

        chapter_records.append({
            "id": chapter_id,
            "title": chapter["title"],
            "status": "pending",
            "output_path": None,
            "error": None,
            "started_at": None,
            "completed_at": None,
        })

    manifest = {
        "job_id": job_id,
        "title": title,
        "status": "created",
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "chapters": chapter_records,
    }

    path = save_manifest(manifest)
    return manifest, path


def load_job(job_id):
    path = job_path(job_id)

    if not path.exists():
        raise FileNotFoundError(f"Job not found: {job_id}")

    return json.loads(path.read_text(encoding="utf-8"))


def update_chapter(job_id, chapter_id, status, output_path=None, error=None):
    allowed_statuses = {"pending", "rendering", "completed", "failed"}

    if status not in allowed_statuses:
        raise ValueError(f"Unsupported chapter status: {status}")

    manifest = load_job(job_id)

    chapter = next(
        (item for item in manifest["chapters"] if item["id"] == chapter_id),
        None,
    )

    if chapter is None:
        raise ValueError(f"Chapter not found: {chapter_id}")

    chapter["status"] = status
    chapter["error"] = error

    if output_path is not None:
        chapter["output_path"] = str(output_path)

    if status == "rendering":
        chapter["started_at"] = utc_now()
        chapter["completed_at"] = None

    elif status == "completed":
        chapter["completed_at"] = utc_now()
        chapter["error"] = None

    elif status == "pending":
        chapter["started_at"] = None
        chapter["completed_at"] = None
        chapter["error"] = None

    statuses = [item["status"] for item in manifest["chapters"]]

    if all(item == "completed" for item in statuses):
        manifest["status"] = "completed"
    elif any(item == "rendering" for item in statuses):
        manifest["status"] = "running"
    elif any(item == "failed" for item in statuses):
        manifest["status"] = "failed"
    else:
        manifest["status"] = "created"

    save_manifest(manifest)
    return manifest


def get_pending_chapters(job_id):
    manifest = load_job(job_id)

    return [
        chapter
        for chapter in manifest["chapters"]
        if chapter["status"] != "completed"
    ]
