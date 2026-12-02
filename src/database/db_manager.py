import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone

from matplotlib.pylab import record

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "drone_security.db"


class DatabaseManager:

    def __init__(self, db_path=DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row

        self.create_tables()
    
    def create_tables(self):
        cursor = self.connection.cursor()

        # Drone telemetry table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS telemetry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                frame_id TEXT,
                drone_id TEXT,
                timestamp TEXT,
                latitude REAL,
                longitude REAL,
                altitude REAL,
                zone TEXT,
                object_type TEXT,
                activity TEXT,
                source TEXT
            )
        """)

        # Object detection table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_name TEXT,
                confidence REAL,
                image_path TEXT,
                timestamp TEXT
            )
        """)

        # Security alerts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                frame_id TEXT,
                drone_id TEXT,
                zone TEXT,
                severity TEXT,
                reason TEXT,
                timestamp TEXT
            )
        """)
# Prevent duplicate security alerts
        cursor.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_alert
    ON alerts (frame_id, drone_id, timestamp)
""")        

        self.connection.commit()
        
    
    def insert_telemetry(self, record):
        existing = self.connection.execute("""
            SELECT id FROM telemetry
            WHERE frame_id IS ?
            AND drone_id IS ?
            AND timestamp IS ?
            LIMIT 1
        """, (
        record.get("frame_id"),
        record.get("drone_id"),
        record.get("timestamp")
    )).fetchone()

    # Insert only if the record is new
        if existing is None:

            self.connection.execute("""
            INSERT INTO telemetry (
                frame_id, drone_id, timestamp,
                latitude, longitude, altitude,
                zone, object_type, activity, source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            record.get("frame_id"),
            record.get("drone_id"),
            record.get("timestamp"),
            record.get("latitude"),
            record.get("longitude"),
            record.get("altitude_m"),
            record.get("zone"),
            record.get("object_type"),
            record.get("activity"),
            record.get("source")
        ))

        self.connection.commit()
        

    def insert_detection(self, detection, image_path=None):

        existing = self.connection.execute("""
            SELECT id FROM detections
            WHERE object_name = ?
            AND confidence = ?
            AND image_path IS ?
            LIMIT 1
        """, (
            detection.get("object"),
            detection.get("confidence"),
            image_path
        )).fetchone()

        if existing is None:

            self.connection.execute("""
                INSERT INTO detections (
                    object_name, confidence, image_path, timestamp
                )
                VALUES (?, ?, ?, ?)
            """, (
                detection.get("object"),
                detection.get("confidence"),
                image_path,
                datetime.now(timezone.utc).isoformat()
            ))

            self.connection.commit()
        

    
    def insert_alert(self, alert):

        self.connection.execute("""
        INSERT OR IGNORE INTO alerts (
            frame_id, drone_id, zone,
            severity, reason, timestamp
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        alert.get("frame_id"),
        alert.get("drone_id"),
        alert.get("zone"),
        alert.get("severity"),
        json.dumps(alert.get("reasons", [])),
        alert.get("timestamp")
    ))

        self.connection.commit()


    def get_alerts(self):

        cursor = self.connection.execute(
            "SELECT * FROM alerts ORDER BY id DESC"
        )

        return [dict(row) for row in cursor.fetchall()]
        

    def get_telemetry(self):

        cursor = self.connection.execute(
            "SELECT * FROM telemetry ORDER BY id DESC"
        )

        return [dict(row) for row in cursor.fetchall()]
        

    def get_detections(self):

        cursor = self.connection.execute(
            "SELECT * FROM detections ORDER BY id DESC"
        )

        return [dict(row) for row in cursor.fetchall()]
        

    def get_statistics(self):

        cursor = self.connection.cursor()

        telemetry_count = cursor.execute(
            "SELECT COUNT(*) FROM telemetry"
        ).fetchone()[0]

        detection_count = cursor.execute(
            "SELECT COUNT(*) FROM detections"
        ).fetchone()[0]

        alert_count = cursor.execute(
            "SELECT COUNT(*) FROM alerts"
        ).fetchone()[0]

        return {
            "telemetry_records": telemetry_count,
            "detections": detection_count,
            "security_alerts": alert_count
        }
        

    def close(self):
        self.connection.close()


if __name__ == "__main__":

    db = DatabaseManager()

    print("\nDRONE SECURITY DATABASE")
    print("=" * 35)

    print("Database created successfully!")

    print("\nDatabase statistics:")
    print(json.dumps(db.get_statistics(), indent=4))

    db.close()

    print("\nDATABASE INITIALIZATION COMPLETED!")
    
