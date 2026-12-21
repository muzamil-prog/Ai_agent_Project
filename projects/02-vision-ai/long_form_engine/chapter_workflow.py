from long_form_engine.chapter_renderer import render_chapter, validate_video
from long_form_engine.job_manager import update_chapter, load_job

def render_job_chapter(
    job_id,
    chapter_id,
    image_path,
    audio_path,
    output_path,
    width=1280,
    height=720,
    fps=24,
):
    manifest = load_job(job_id)
    chapter = next(
        (item for item in manifest["chapters"] if item["id"] == chapter_id),
        None,
    )

    if chapter is None:
        raise ValueError(f"Chapter not found: {chapter_id}")

    if chapter["status"] == "completed":
        existing_output = chapter.get("output_path")
        if existing_output and validate_video(existing_output):
            print(f"Chapter already completed and valid: {chapter_id}")
            return existing_output

        print(f"Completed output is missing or invalid; rebuilding: {chapter_id}")

    update_chapter(job_id, chapter_id, "rendering")

    try:
        result = render_chapter(
            image_path=image_path,
            audio_path=audio_path,
            output_path=output_path,
            width=width,
            height=height,
            fps=fps,
        )

        if not validate_video(result):
            raise RuntimeError(f"Output validation failed: {result}")

        update_chapter(
            job_id, chapter_id, "completed", output_path=result
        )
        print(f"Job chapter completed: {chapter_id}")
        return result

    except Exception as exc:
        update_chapter(
            job_id, chapter_id, "failed", error=str(exc)
        )
        raise
