
import base64
import io
from pathlib import Path

from PIL import Image


BASE_DIR = Path(__file__).resolve().parent.parent

MASTER_REFERENCE = (
    BASE_DIR
    / "assets"
    / "images"
    / "references"
    / "ayaan_master_reference.png"
)


class CharacterReference:

    def __init__(self):
        if not MASTER_REFERENCE.exists():
            raise FileNotFoundError(
                f"Master reference not found: {MASTER_REFERENCE}"
            )

        self.image_path = MASTER_REFERENCE

    def get_reference_base64(self):
        image = Image.open(self.image_path).convert("RGB")

        buffer = io.BytesIO()
        image.save(buffer, format="WEBP", quality=95)

        return base64.b64encode(
            buffer.getvalue()
        ).decode("ascii")

    def get_image_info(self):
        image = Image.open(self.image_path)

        return {
            "path": str(self.image_path),
            "size": image.size,
            "mode": image.mode
        }


if __name__ == "__main__":
    reference = CharacterReference()

    print("CHARACTER REFERENCE SERVICE")
    print("Image information:", reference.get_image_info())

    encoded = reference.get_reference_base64()

    print("Base64 generated:", bool(encoded))
    print("Encoded length:", len(encoded))
    print("REFERENCE TEST: PASSED")
