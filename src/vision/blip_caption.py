
import sys
import torch
from PIL import Image
from pathlib import Path
from transformers import (
    BlipProcessor,
    BlipForConditionalGeneration
)

MODEL_NAME = "Salesforce/blip-image-captioning-base"

class BLIPCaptioner:

    def __init__(self):

        print("Loading BLIP vision model...")

        self.device = (
            "mps" if torch.backends.mps.is_available()
            else "cpu"
        )

        print(f"Using device: {self.device}")

        self.processor = BlipProcessor.from_pretrained(
            MODEL_NAME
        )

        self.model = BlipForConditionalGeneration.from_pretrained(
            MODEL_NAME
        )

        self.model.to(self.device)
        self.model.eval()

        print("BLIP model loaded successfully!")

    def generate_caption(self, image_path):

        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        image = Image.open(image_path).convert("RGB")

        inputs = self.processor(
            images=image,
            return_tensors="pt"
        ).to(self.device)

        with torch.inference_mode():

            output = self.model.generate(
                **inputs,
                max_new_tokens=50,
                num_beams=5
            )

        caption = self.processor.decode(
            output[0],
            skip_special_tokens=True
        )

        return caption


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print(
            "Usage: python src/vision/blip_caption.py "
            "path/to/image.jpg"
        )
        sys.exit(1)

    captioner = BLIPCaptioner()

    caption = captioner.generate_caption(sys.argv[1])

    print("\n" + "=" * 50)
    print("DRONE IMAGE ANALYSIS")
    print("=" * 50)

    print(f"Image: {sys.argv[1]}")
    print(f"AI Caption: {caption}")

    print("=" * 50)
