from services import persistent_image_queue as queue
from services.providers.base import ImageProvider

class AIHordeProvider(ImageProvider):
    name = "aihorde"

    def submit(self, prompt, filename, **options):
        request_id = queue.submit(
            prompt=prompt,
            filename=filename,
            width=options.get("width", 576),
            height=options.get("height", 320),
            steps=options.get("steps", 10),
            source_image=options.get("source_image"),
            denoising_strength=options.get("denoising_strength", 0.35),
            control_type=options.get("control_type"),
            control_strength=options.get("control_strength", 0.7),
        )

        return {
            "provider": self.name,
            "request_id": request_id,
            "status": "submitted",
        }

    def poll(self, request_id, output_dir=None):
        if output_dir is None:
            output_dir = "assets/images"

        return queue.poll(request_id, output_dir)
