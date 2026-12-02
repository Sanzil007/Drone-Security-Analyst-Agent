
import cv2
from ultralytics import YOLO
from pathlib import Path

# Load YOLOv8 model
model = YOLO("yolov8n.pt")

# Input image
image_path = "data/images/normal/truck.jpg"

# Load image
image = cv2.imread(image_path)

if image is None:
    raise FileNotFoundError(f"Image not found: {image_path}")

# Run object detection
results = model(image)

# Display detected objects
for result in results:
    for box in result.boxes:
        class_id = int(box.cls[0])
        confidence = float(box.conf[0])
        label = model.names[class_id]

        print(f"Object: {label}, Confidence: {confidence:.2f}")

# Save annotated image
output_path = Path("data/processed/truck_detected.jpg")
output_path.parent.mkdir(parents=True, exist_ok=True)

annotated_image = results[0].plot()
cv2.imwrite(str(output_path), annotated_image)

print("\nYOLO OBJECT DETECTION COMPLETED!")
print(f"Output saved at: {output_path}")
