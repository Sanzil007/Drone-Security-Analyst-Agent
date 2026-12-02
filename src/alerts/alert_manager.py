
import sqlite3
import json
from datetime import datetime

DB_PATH = "data/drone_security.db"


def get_security_alerts():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("SELECT * FROM alerts")

    alerts = [dict(row) for row in cursor.fetchall()]

    conn.close()
    return alerts


def analyze_alerts():
    print("\n" + "=" * 45)
    print("DRONE SECURITY ALERT MANAGEMENT")
    print("=" * 45)

    alerts = get_security_alerts()

    if not alerts:
        print("No security alerts found.")
        return

    high = 0
    medium = 0
    low = 0

    for alert in alerts:
        severity = str(alert.get("severity", "")).upper()

        if severity == "HIGH":
            high += 1
        elif severity == "MEDIUM":
            medium += 1
        else:
            low += 1

        print("\nAlert ID:", alert.get("id"))
        print("Severity:", severity)
        print("Details:", alert)

    print("\n" + "=" * 45)
    print("ALERT SUMMARY")
    print("=" * 45)

    print("Total Alerts:", len(alerts))
    print("High Severity:", high)
    print("Medium Severity:", medium)
    print("Low Severity:", low)

    print("\nALERT ANALYSIS COMPLETED!")


if __name__ == "__main__":
    analyze_alerts()
