from pathlib import Path

import cv2
import numpy as np


class ImageQualityEvaluator:

    def evaluate(self, image_path):

        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        image = cv2.imread(str(image_path))

        if image is None:
            raise ValueError("Unable to read image.")

        height, width = image.shape[:2]

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        brightness = float(np.mean(gray))
        contrast = float(np.std(gray))

        sharpness = float(
            cv2.Laplacian(
                gray,
                cv2.CV_64F
            ).var()
        )

        return {
            "image": image_path.name,
            "width": width,
            "height": height,
            "brightness": round(brightness, 2),
            "contrast": round(contrast, 2),
            "sharpness": round(sharpness, 2)
        }


if __name__ == "__main__":

    evaluator = ImageQualityEvaluator()

    result = evaluator.evaluate(
        "assets/images/pulid_tests/scene_01_pulid.png"
    )

    print("\nIMAGE QUALITY REPORT")
    print("=" * 35)

    for key, value in result.items():
        print(f"{key}: {value}")
