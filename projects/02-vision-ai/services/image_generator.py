import time
from pathlib import Path

from services.providers.manager import ProviderManager

BASE_DIR = Path(__file__).resolve().parent.parent

class ImageGenerator:
    """Backward-compatible image generation facade."""

    def __init__(self, provider_manager=None):
        self.manager = provider_manager or ProviderManager()

    def generate_image(
        self,
        prompt,
        filename="test_image.png",
        source_image=None,
        denoising_strength=0.35,
        control_type=None,
        control_strength=0.7,
        output_dir=None,
        width=512,
        height=512,
        steps=20
    ):
        if output_dir is None:
            destination = BASE_DIR / "assets" / "images"
        else:
            destination = Path(output_dir)
            if not destination.is_absolute():
                destination = BASE_DIR / destination

        destination.mkdir(parents=True, exist_ok=True)

        provider = self.manager.get_provider()

        request = provider.submit(
            prompt=prompt,
            filename=filename,
            source_image=source_image,
            denoising_strength=denoising_strength,
            control_type=control_type,
            control_strength=control_strength,
            output_dir=str(destination),
            width=width,
            height=height,
            steps=steps,
        )

        request_id = request["request_id"]
        print("Provider:", request["provider"])
        print("Persistent request ID:", request_id)

        for attempt in range(120):
            result = provider.poll(request_id, str(destination))

            if result and result.get("status") == "completed":
                output_path = result["output_path"]
                print("Image generated:", output_path)
                return output_path

            if result and result.get("status") == "failed":
                raise RuntimeError("Image generation failed.")

            print(f"Waiting for image... {attempt + 1}/120")
            time.sleep(5)

        raise TimeoutError(
            f"Generation still pending. Resume request {request_id} "
            "using the persistent queue poll command."
        )
