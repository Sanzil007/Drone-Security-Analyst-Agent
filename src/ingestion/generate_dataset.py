
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

BASE_DIR = Path(__file__).resolve().parents[2]

TELEMETRY_DIR = BASE_DIR / "data" / "telemetry"
ANNOTATION_DIR = BASE_DIR / "data" / "annotations"

TELEMETRY_DIR.mkdir(parents=True, exist_ok=True)
ANNOTATION_DIR.mkdir(parents=True, exist_ok=True)

ZONES = {
    "main_gate": {"lat": 17.4401, "lon": 78.3489},
    "driveway": {"lat": 17.4405, "lon": 78.3492},
    "garage": {"lat": 17.4408, "lon": 78.3495},
    "backyard": {"lat": 17.4412, "lon": 78.3498},
    "perimeter": {"lat": 17.4416, "lon": 78.3501}
}

SCENARIOS = [
    ("person", "none", "walking", "main_gate", "normal"),
    ("person", "none", "standing", "driveway", "normal"),
    ("person", "none", "walking", "garage", "normal"),
    ("person", "none", "loitering", "main_gate", "suspicious"),
    ("person", "none", "unauthorized_entry", "backyard", "suspicious"),
    ("person", "none", "running", "perimeter", "suspicious"),
    ("truck", "blue", "entering", "main_gate", "normal"),
    ("truck", "blue", "parked", "garage", "normal"),
    ("truck", "blue", "repeat_visit", "main_gate", "suspicious"),
    ("car", "white", "entering", "main_gate", "normal"),
    ("car", "black", "parked", "driveway", "normal"),
    ("car", "red", "leaving", "main_gate", "normal"),
    ("motorcycle", "black", "entering", "main_gate", "normal"),
    ("person", "none", "walking", "backyard", "suspicious"),
    ("person", "none", "standing", "perimeter", "normal"),
    ("truck", "white", "leaving", "main_gate", "normal"),
    ("person", "none", "walking", "driveway", "normal"),
    ("car", "silver", "entering", "garage", "normal"),
    ("person", "none", "loitering", "garage", "suspicious"),
    ("van", "white", "entering", "main_gate", "normal")
]

START_TIME = datetime(2026, 12, 1, 0, 0, 0)

records = []

for i in range(100):
    object_type, colour, activity, zone, classification = SCENARIOS[i % 20]

    timestamp = START_TIME + timedelta(minutes=i * 10)

    # Special midnight security incident
    if i in [1, 2, 3]:
        object_type = "person"
        colour = "none"
        activity = "loitering"
        zone = "main_gate"
        classification = "suspicious"

    # Restricted backyard intrusion
    if i == 12:
        object_type = "person"
        activity = "unauthorized_entry"
        zone = "backyard"
        classification = "suspicious"

    # Repeated blue truck visit
    if i in [54, 84]:
        object_type = "truck"
        colour = "blue"
        activity = "repeat_visit"
        zone = "main_gate"
        classification = "suspicious"

    coordinates = ZONES[zone]

    record = {
        "frame_id": f"FRAME_{i + 1:04d}",
        "timestamp": timestamp.isoformat(),
        "drone_id": "DRONE_001",
        "latitude": round(coordinates["lat"] + random.uniform(-0.0001, 0.0001), 6),
        "longitude": round(coordinates["lon"] + random.uniform(-0.0001, 0.0001), 6),
        "altitude_m": round(random.uniform(25, 60), 2),
        "zone": zone,
        "object_type": object_type,
        "object_colour": colour,
        "activity": activity,
        "ground_truth": classification,
        "source": "simulated"
    }

    records.append(record)

telemetry_file = TELEMETRY_DIR / "drone_telemetry.json"
annotation_file = ANNOTATION_DIR / "ground_truth.json"

with open(telemetry_file, "w") as file:
    json.dump(records, file, indent=4)

with open(annotation_file, "w") as file:
    json.dump(records, file, indent=4)

print("=" * 50)
print("DRONE DATASET GENERATED SUCCESSFULLY")
print("=" * 50)
print(f"Total records: {len(records)}")
print(f"Normal events: {sum(r['ground_truth'] == 'normal' for r in records)}")
print(f"Suspicious events: {sum(r['ground_truth'] == 'suspicious' for r in records)}")
print(f"Zones covered: {len(ZONES)}")
print(f"Telemetry: {telemetry_file}")
print(f"Ground truth: {annotation_file}")
