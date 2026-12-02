
import cv2
import os
import json
import argparse
from datetime import datetime

VIDEO_DIR = "data/videos"
FRAME_DIR = "data/images/normal"
METADATA_DIR = "data/processed"

os.makedirs(FRAME_DIR, exist_ok=True)
os.makedirs(METADATA_DIR, exist_ok=True)


def ingest_video(video_path, frame_interval=2):

    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError("Unable to open video file.")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps <= 0 or total_frames <= 0:
        cap.release()
        raise ValueError("Invalid video: FPS or frame count is zero.")

    if frame_interval <= 0:
        cap.release()
        raise ValueError("Frame interval must be greater than zero.")

    duration = total_frames / fps if fps > 0 else 0

    print("\n================================")
    print("DRONE VIDEO INGESTION")
    print("================================")

    print(f"Video: {video_path}")
    print(f"FPS: {fps:.2f}")
    print(f"Total frames: {total_frames}")
    print(f"Duration: {duration:.2f} seconds")

    frame_metadata = []

    frame_number = 0
    saved_count = 0

    interval = max(1, int(fps * frame_interval))

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        if frame_number % interval == 0:

            timestamp = frame_number / fps if fps > 0 else 0

            filename = f"video_frame_{saved_count:05d}.jpg"

            output_path = os.path.join(
                FRAME_DIR, filename
            )

            cv2.imwrite(output_path, frame)

            frame_metadata.append({
                "frame_id": saved_count,
                "original_frame_number": frame_number,
                "timestamp_seconds": round(timestamp, 2),
                "image_path": output_path,
                "source_video": os.path.basename(video_path),
                "ingestion_time": datetime.now().isoformat()
            })

            saved_count += 1

        frame_number += 1

    cap.release()

    metadata_path = os.path.join(
        METADATA_DIR, "video_metadata.json"
    )

    with open(metadata_path, "w") as file:
        json.dump(frame_metadata, file, indent=4)

    print("\n================================")
    print("VIDEO INGESTION COMPLETED")
    print("================================")

    print(f"Frames extracted: {saved_count}")
    print(f"Frames saved in: {FRAME_DIR}")
    print(f"Metadata saved: {metadata_path}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Drone Video Ingestion Module"
    )

    parser.add_argument("video", help="Path to drone video")

    parser.add_argument(
        "--interval",
        type=float,
        default=2,
        help="Seconds between extracted frames"
    )

    args = parser.parse_args()

    ingest_video(args.video, args.interval)
