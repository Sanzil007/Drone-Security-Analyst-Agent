
import sqlite3
import chromadb
import json
import os

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

DB_PATH = BASE_DIR / "data" / "drone_security.db"
VECTOR_PATH = BASE_DIR / "data" / "chroma_db"

# Initialize ChromaDB
client = chromadb.PersistentClient(path=VECTOR_PATH)

collection = client.get_or_create_collection(
    name="drone_security_events",
    metadata={"description": "Drone security incidents"}
)


def load_alerts():

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()
    cursor.execute("SELECT * FROM alerts")

    alerts = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return alerts


def store_alerts():

    alerts = load_alerts()

    if not alerts:
        print("No alerts found in database.")
        return

    ids = []
    documents = []
    metadatas = []

    for alert in alerts:

        alert_id = str(alert["id"])

        reason = alert.get("reason", "")
        if isinstance(reason, str):
            try:
                reason = json.loads(reason)
            except json.JSONDecodeError:
                pass

        document = (
            f"Drone: {alert['drone_id']}. "
            f"Zone: {alert['zone']}. "
            f"Object activity: {reason}. "
            f"Severity: {alert['severity']}. "
            f"Timestamp: {alert['timestamp']}."
        )

        ids.append(alert_id)
        documents.append(document)

        metadatas.append({
            "drone_id": str(alert["drone_id"]),
            "zone": str(alert["zone"]),
            "severity": str(alert["severity"]),
            "timestamp": str(alert["timestamp"])
        })

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )

    print("\nCHROMADB VECTOR DATABASE")
    print("=" * 40)
    print("Alerts loaded:", len(alerts))
    print("Vectors stored:", collection.count())
    print("Storage:", VECTOR_PATH)
    print("\nVECTOR DATABASE INITIALIZATION COMPLETED!")


if __name__ == "__main__":
    store_alerts()
