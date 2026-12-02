
import os
import sys
import json
from datetime import datetime

import torch
from PIL import Image
from ultralytics import YOLO
from transformers import BlipProcessor, BlipForConditionalGeneration


class DroneVisionPipeline:

    def __init__(self):
        print("Loading YOLOv8 model...")

        self.yolo = YOLO("yolov8n.pt")

        print("Loading BLIP vision model...")

        self.processor = BlipProcessor.from_pretrained(
            "Salesforce/blip-image-captioning-base"
        )

        self.caption_model = BlipForConditionalGeneration.from_pretrained(
            "Salesforce/blip-image-captioning-base"
        )

        self.device = (
            "mps" if torch.backends.mps.is_available()
            else "cuda" if torch.cuda.is_available()
            else "cpu"
        )

        self.caption_model.to(self.device)

        print(f"Models loaded successfully! Device: {self.device}")

    def detect_objects(self, image_path):

        results = self.yolo(image_path)

        detections = []

        for result in results:
            for box in result.boxes:

                class_id = int(box.cls[0])
                confidence = float(box.conf[0])
                object_name = self.yolo.names[class_id]

                detections.append({
                    "object": object_name,
                    "confidence": round(confidence, 3)
                })

        return detections

    def generate_caption(self, image_path):

        image = Image.open(image_path).convert("RGB")

        inputs = self.processor(
            images=image,
            return_tensors="pt"
        ).to(self.device)

        with torch.no_grad():
            output = self.caption_model.generate(
                **inputs,
                max_new_tokens=50
            )

        caption = self.processor.decode(
            output[0],
            skip_special_tokens=True
        )

        return caption

    def analyze_image(self, image_path):

        if not os.path.exists(image_path):
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        print("\n" + "=" * 55)
        print("DRONE SECURITY VISION PIPELINE")
        print("=" * 55)

        print("\nRunning YOLOv8 object detection...")

        detections = self.detect_objects(image_path)

        print("Generating BLIP image caption...")

        caption = self.generate_caption(image_path)

        suspicious_objects = [
            "knife",
            "gun",
            "rifle"
        ]

        flagged = [
            item for item in detections
            if item["object"].lower() in suspicious_objects
        ]

        report = {
            "image": image_path,
            "timestamp": datetime.now().isoformat(),
            "caption": caption,
            "total_objects": len(detections),
            "detections": detections,
            "potentially_suspicious_objects": flagged,
            "alert": len(flagged) > 0
        }

        print("\nIMAGE ANALYSIS RESULTS")
        print("-" * 55)

        print("Caption:", caption)
        print("Total objects:", len(detections))

        for item in detections:
            print(
                f"Object: {item['object']} | "
                f"Confidence: {item['confidence']}"
            )

        print("\nPotentially suspicious objects:", flagged)
        print("Alert:", report["alert"])

        os.makedirs("data/reports", exist_ok=True)

        report_path = "data/reports/vision_report.json"

        with open(report_path, "w") as file:
            json.dump(report, file, indent=4)

        print("\nReport saved:", report_path)
        print("\nVISION PIPELINE COMPLETED SUCCESSFULLY!")

        return report


if __name__ == "__main__":

    if len(sys.argv) < 2:
        print(
            "Usage: python src/vision/vision_pipeline.py "
            "<image_path>"
        )
        sys.exit(1)

    pipeline = DroneVisionPipeline()

    pipeline.analyze_image(sys.argv[1])
