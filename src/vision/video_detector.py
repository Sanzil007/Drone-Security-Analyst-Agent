
import os
import json
import argparse
from pathlib import Path
from datetime import datetime

from ultralytics import YOLO


# Project directories
IMAGE_DIR = Path("data/images/normal")
OUTPUT_DIR = Path("data/processed/video_detections")
REPORT_DIR = Path("data/reports")

# Detection configuration
MODEL_NAME = "yolov8n.pt"
CONFIDENCE_THRESHOLD = 0.40
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def load_model():
    """Load YOLOv8 model."""
    print("Loading YOLOv8 model...")
    model = YOLO(MODEL_NAME)
    print("YOLOv8 model loaded successfully!")
    return model


def detect_objects(model, image_path):
    """Detect objects in one extracted video frame."""

    results = model.predict(
        source=str(image_path),
        conf=CONFIDENCE_THRESHOLD,
        verbose=False
    )

    detections = []

    for result in results:
        for box in result.boxes:

            class_id = int(box.cls[0])
            confidence = float(box.conf[0])
            object_name = model.names[class_id]

            coordinates = box.xyxy[0].tolist()

            detections.append({
                "object": object_name,
                "class_id": class_id,
                "confidence": round(confidence, 3),
                "bounding_box": {
                    "x1": round(coordinates[0], 2),
                    "y1": round(coordinates[1], 2),
                    "x2": round(coordinates[2], 2),
                    "y2": round(coordinates[3], 2)
                }
            })

        # Save annotated frame
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        output_path = OUTPUT_DIR / f"{image_path.stem}_detected.jpg"

        result.save(filename=str(output_path))

    return detections


def process_video_frames(image_dir=IMAGE_DIR):

    print("\n====================================")
    print("DRONE VIDEO OBJECT DETECTION")
    print("====================================")

    if not image_dir.exists():
        raise FileNotFoundError(
            f"Image directory not found: {image_dir}"
        )

    image_files = sorted([
        path for path in image_dir.iterdir()
        if path.suffix.lower() in IMAGE_EXTENSIONS
    ])

    if not image_files:
        raise FileNotFoundError(
            f"No extracted frames found in {image_dir}"
        )

    model = load_model()

    all_results = []

    for index, image_path in enumerate(image_files, start=1):

        print(
            f"\nProcessing frame {index}/{len(image_files)}: "
            f"{image_path.name}"
        )

        detections = detect_objects(model, image_path)

        frame_result = {
            "frame_id": image_path.stem,
            "image": str(image_path),
            "timestamp": datetime.now().isoformat(),
            "total_objects": len(detections),
            "detections": detections,
            "review_required": False
        }

        all_results.append(frame_result)

        for detection in detections:
            print(
                f"Object: {detection['object']} | "
                f"Confidence: {detection['confidence']}"
            )

    # Summary
    total_objects = sum(
        frame["total_objects"] for frame in all_results
    )

    report = {
        "project": "Drone Security Analyst Agent",
        "analysis_type": "YOLOv8 Video Detection",
        "total_frames": len(image_files),
        "total_objects_detected": total_objects,
        "frames": all_results,
        "completed_at": datetime.now().isoformat()
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / "video_detection_report.json"

    with open(report_path, "w") as file:
        json.dump(report, file, indent=4)

    print("\n====================================")
    print("VIDEO DETECTION COMPLETED")
    print("====================================")
    print(f"Frames processed: {len(image_files)}")
    print(f"Objects detected: {total_objects}")
    print(f"Annotated frames: {OUTPUT_DIR}")
    print(f"Report saved: {report_path}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Drone video frame object detection"
    )

    parser.add_argument(
        "--input",
        default=str(IMAGE_DIR),
        help="Directory containing extracted video frames"
    )

    args = parser.parse_args()

    process_video_frames(Path(args.input))
