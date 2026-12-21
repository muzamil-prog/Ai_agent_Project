from long_form_engine.job_manager import load_job
from long_form_engine.chapter_renderer import validate_video
from long_form_engine.chapter_workflow import render_job_chapter

def run_job(job_id, chapter_assets, stop_on_error=True):
    manifest = load_job(job_id)
    chapters = manifest["chapters"]

    print(f"Starting job: {manifest['title']}")
    print(f"Total chapters: {len(chapters)}")

    for index, chapter in enumerate(chapters, start=1):
        chapter_id = chapter["id"]
        recorded_output = chapter.get("output_path")

        print(f"\n========== CHAPTER {index}/{len(chapters)} ==========")
        print(f"ID: {chapter_id}")
        print(f"Title: {chapter['title']}")

        if chapter["status"] == "completed" and recorded_output:
            if validate_video(recorded_output):
                print("Skipping completed chapter: output is valid.")
                continue
            print("Completed output is missing or invalid. Rebuilding.")

        if chapter_id not in chapter_assets:
            message = f"Missing input paths for chapter: {chapter_id}"
            print(message)
            if stop_on_error:
                break
            continue

        assets = chapter_assets[chapter_id]

        try:
            render_job_chapter(
                job_id=job_id,
                chapter_id=chapter_id,
                image_path=assets["image_path"],
                audio_path=assets["audio_path"],
                output_path=assets["output_path"],
                width=assets.get("width", 1280),
                height=assets.get("height", 720),
                fps=assets.get("fps", 24),
            )
        except Exception as exc:
            print(f"Chapter failed: {chapter_id}")
            print(f"Error: {exc}")
            if stop_on_error:
                print("Stopping job. Fix the issue and run again to resume.")
                break

    final_manifest = load_job(job_id)
    completed = sum(
        item["status"] == "completed"
        and item.get("output_path")
        and validate_video(item["output_path"])
        for item in final_manifest["chapters"]
    )
    total = len(final_manifest["chapters"])

    print("\n========== JOB SUMMARY ==========")
    print(f"Job: {job_id}")
    print(f"Valid completed chapters: {completed}/{total}")
    print(f"Manifest status: {final_manifest['status']}")

    return final_manifest
