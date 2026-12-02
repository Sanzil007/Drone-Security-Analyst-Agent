import json
from pathlib import Path
from src.database.db_manager import DatabaseManager


def load_json(path):
    file_path = Path(path)

    if not file_path.exists():
        print(f"File not found: {path}")
        return None

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def main():

    db = DatabaseManager()

    print("\nDRONE DATA INGESTION")
    print("=" * 40)

    # 1. Import telemetry
    telemetry = load_json("data/telemetry/drone_telemetry.json")

    telemetry_count = 0

    if isinstance(telemetry, list):
        for record in telemetry:
            db.insert_telemetry(record)
            telemetry_count += 1

    print(f"Telemetry imported: {telemetry_count}")

    # 2. Import vision report
    vision = load_json("data/reports/vision_report.json")

    vision_count = 0

    if isinstance(vision, dict):
        for detection in vision.get("detections", []):
            db.insert_detection(
                detection,
                vision.get("image")
            )
            vision_count += 1

    print(f"Vision detections imported: {vision_count}")

    # 3. Import video detection report
    video = load_json(
        "data/reports/video_detection_report.json"
    )

    video_count = 0

    if isinstance(video, dict):
        for detection in video.get("detections", []):
            db.insert_detection(detection)
            video_count += 1

    print(f"Video detections imported: {video_count}")

    # 4. Import suspicious activity alerts
    suspicious = load_json(
        "data/reports/suspicious_activity_report.json"
    )

    alert_count = 0

    if isinstance(suspicious, dict):
        for alert in suspicious.get("alerts", []):
            db.insert_alert(alert)
            alert_count += 1

    print(f"Security alerts imported: {alert_count}")

    # 5. Display database statistics
    print("\nDATABASE STATISTICS")
    print("=" * 40)

    print(json.dumps(db.get_statistics(), indent=4))

    db.close()

    print("\nDATA INGESTION COMPLETED!")


if __name__ == "__main__":
    main()
