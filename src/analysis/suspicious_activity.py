
import json
import argparse
from pathlib import Path
from datetime import datetime, timezone


# Security rules: customise these according to your project.
RESTRICTED_ZONES = {
    "restricted",
    "restricted_area",
    "no_entry",
    "no_fly"
}

SUSPICIOUS_ACTIVITIES = {
    "running",
    "loitering",
    "unauthorized_entry"
}

SUSPICIOUS_OBJECTS = {
    "weapon",
    "gun",
    "knife"
}


def load_json(file_path):
    path = Path(file_path)

    if not path.exists():
        print(f"Warning: File not found: {path}")
        return []

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def analyse_telemetry(records):
    alerts = []

    for record in records:
        if not isinstance(record, dict):
            continue

        reasons = []

        zone = str(record.get("zone", "")).lower()
        activity = str(record.get("activity", "")).lower()
        object_type = str(record.get("object_type", "")).lower()

        if zone in RESTRICTED_ZONES:
            reasons.append("Activity detected in restricted zone")

        if activity in SUSPICIOUS_ACTIVITIES:
            reasons.append(f"Suspicious activity: {activity}")

        if object_type in SUSPICIOUS_OBJECTS:
            reasons.append(f"Suspicious object: {object_type}")

        if reasons:
            alerts.append({
                "frame_id": record.get("frame_id"),
                "timestamp": record.get("timestamp"),
                "drone_id": record.get("drone_id"),
                "zone": zone,
                "object_type": object_type,
                "activity": activity,
                "severity": "HIGH",
                "reasons": reasons
            })

    return alerts


def extract_detections(data):
    """Read object detections from different report structures."""

    if isinstance(data, list):
        for item in data:
            yield from extract_detections(item)

    elif isinstance(data, dict):
        if any(key in data for key in ("object", "class", "label")):
            yield data

        for key, value in data.items():
            if isinstance(value, (dict, list)):
                yield from extract_detections(value)


def analyse_video(report):
    alerts = []

    for detection in extract_detections(report):
        label = str(
            detection.get("object")
            or detection.get("class")
            or detection.get("label")
            or ""
        ).lower()

        if label in SUSPICIOUS_OBJECTS:
            alerts.append({
                "object": label,
                "confidence": detection.get("confidence"),
                "severity": "HIGH",
                "reasons": [
                    f"Potentially suspicious object detected: {label}"
                ]
            })

    return alerts


def main():
    parser = argparse.ArgumentParser(
        description="Drone suspicious activity analysis"
    )

    parser.add_argument(
        "--telemetry",
        default="data/telemetry/drone_telemetry.json"
    )

    parser.add_argument(
        "--video-report",
        default="data/reports/video_detection_report.json"
    )

    parser.add_argument(
        "--output",
        default="data/reports/suspicious_activity_report.json"
    )

    args = parser.parse_args()

    print("\n" + "=" * 45)
    print("DRONE SUSPICIOUS ACTIVITY ANALYSIS")
    print("=" * 45)

    telemetry = load_json(args.telemetry)
    video_report = load_json(args.video_report)

    if not isinstance(telemetry, list):
        raise ValueError("Telemetry JSON must contain a list of records.")

    telemetry_alerts = analyse_telemetry(telemetry)
    video_alerts = analyse_video(video_report)

    all_alerts = telemetry_alerts + video_alerts

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_telemetry_records": len(telemetry),
        "telemetry_alerts": len(telemetry_alerts),
        "video_alerts": len(video_alerts),
        "total_alerts": len(all_alerts),
        "alert": len(all_alerts) > 0,
        "alerts": all_alerts
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(f"\nTelemetry records: {len(telemetry)}")
    print(f"Telemetry alerts: {len(telemetry_alerts)}")
    print(f"Video alerts: {len(video_alerts)}")
    print(f"Total alerts: {len(all_alerts)}")
    print(f"Security alert: {report['alert']}")
    print(f"\nReport saved: {output_path}")

    print("\nSUSPICIOUS ACTIVITY ANALYSIS COMPLETED!")


if __name__ == "__main__":
    main()
