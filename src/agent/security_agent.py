
import os
import json
from pathlib import Path

import chromadb
from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from src.database.db_manager import DatabaseManager



# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

SQLITE_PATH = BASE_DIR / "data" / "drone_security.db"
VECTOR_PATH = BASE_DIR / "data" / "chroma_db"

MODEL_NAME = os.getenv("OLLAMA_MODEL", "qwen3:4b")
COLLECTION_NAME = "drone_security_events"

SYSTEM_PROMPT = """
You are an Advanced Drone Security Intelligence Analyst.

Your responsibilities:
1. Analyze drone security alerts.
2. Identify suspicious activities and repeated incidents.
3. Investigate individual drones.
4. Identify high-risk security zones.
5. Provide evidence-based security recommendations.

Rules:
- Use available tools to retrieve actual database information.
- Never invent incidents, drone IDs or timestamps.
- Distinguish confirmed records from potential threats.
- Explain findings in professional security-report format.
- Mention the evidence supporting your conclusions.
- If information is unavailable, clearly state that.
- Never claim that suspicious activity is confirmed
  malicious activity without verification.

Respond clearly using headings, bullet points and summaries.
"""


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

db = DatabaseManager(db_path=SQLITE_PATH)

client = chromadb.PersistentClient(
    path=str(VECTOR_PATH)
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={
        "description": "Drone security incidents"
    }
)

print("SQLite connected:", SQLITE_PATH)
print("ChromaDB connected:", VECTOR_PATH)
print("Vector records:", collection.count())





# ==========================================
# TOOL 1: SEMANTIC SECURITY SEARCH
# ==========================================


@tool
def search_security_alerts(query: str) -> str:
    """Search security incidents using semantic search."""

    try:
        query_lower = query.lower()

        zones = [
            "main_gate",
            "backyard",
            "garage",
            "perimeter"
        ]

        where_conditions = []

        # Detect security zones
        for zone in zones:
            if zone in query_lower or zone.replace(
                "_", " "
            ) in query_lower:
                where_conditions.append(
                    {"zone": zone}
                )

        # Detect severity
        severities = ["HIGH", "MEDIUM", "LOW"]

        for severity in severities:
            if severity.lower() in query_lower:
                where_conditions.append(
                    {"severity": severity}
                )

        # Build database filter
        where_filter = None

        if len(where_conditions) == 1:
            where_filter = where_conditions[0]

        elif len(where_conditions) > 1:
            where_filter = {
                "$and": where_conditions
            }

        # Check ChromaDB records
        total_vectors = collection.count()

        if total_vectors == 0:
            return (
                "ChromaDB contains no security records. "
                "Please run data ingestion first."
            )

        # Perform semantic search
        results = collection.query(
            query_texts=[query],
            n_results=min(10, total_vectors),
            where=where_filter
        )

        # Extract results
        documents = results.get(
            "documents", [[]]
        )[0]

        metadata = results.get(
            "metadatas", [[]]
        )[0]

        ids = results.get(
            "ids", [[]]
        )[0]

        if not documents:
            return "No matching security incidents found."

        output = []

        for alert_id, document, details in zip(
            ids, documents, metadata
        ):
            output.append(
                f"""
Alert ID: {alert_id}
Details: {document}
Drone ID: {details.get('drone_id')}
Zone: {details.get('zone')}
Severity: {details.get('severity')}
Timestamp: {details.get('timestamp')}
"""
            )

        return "\n".join(output)

    except Exception as e:
        return f"Security search error: {str(e)}"



# ==========================================
# TOOL 2: DATABASE STATISTICS
# ==========================================


@tool
def get_database_statistics() -> str:
    """Get statistics from the SQLite security database."""

    try:
        stats = db.get_statistics()

        return (
            f"Total telemetry records: "
            f"{stats['telemetry_records']}\n"
            f"Total detections: "
            f"{stats['detections']}\n"
            f"Total security alerts: "
            f"{stats['security_alerts']}"
        )

    except Exception as e:
        return f"Database access error: {str(e)}"



# ==========================================
# TOOL 3: DRONE INVESTIGATION
# ==========================================

@tool
def investigate_drone(drone_id: str) -> str:
    """Investigate a drone using its stored security alerts
    and telemetry records.
    """

    try:

        alerts = db.get_alerts()
        telemetry = db.get_telemetry()

        drone_alerts = [
            alert for alert in alerts
            if alert.get("drone_id") == drone_id
        ]

        drone_telemetry = [
            record for record in telemetry
            if record.get("drone_id") == drone_id
        ]

        if not drone_alerts and not drone_telemetry:
            return f"No records found for {drone_id}."

        report = {
            "drone_id": drone_id,
            "total_alerts": len(drone_alerts),
            "total_telemetry_records": len(drone_telemetry),
            "alerts": drone_alerts[:20],
            "recent_telemetry": drone_telemetry[:20]
        }

        return json.dumps(
            report,
            indent=4,
            default=str
        )

    except Exception as e:
        return f"Investigation error: {str(e)}"


# ==========================================
# TOOL 4: REPEATED INCIDENT DETECTION
# ==========================================


@tool
def detect_repeated_incidents() -> str:
    """Analyze repeated security incidents by zone and drone."""

    try:
        alerts = db.get_alerts()

        if not alerts:
            return "No security incidents available."

        zone_counts = {}
        drone_counts = {}
        severity_counts = {}

        for alert in alerts:

            zone = alert.get("zone", "Unknown")
            drone = alert.get("drone_id", "Unknown")
            severity = alert.get("severity", "Unknown")

            zone_counts[zone] = zone_counts.get(zone, 0) + 1
            drone_counts[drone] = drone_counts.get(drone, 0) + 1
            severity_counts[severity] = (
                severity_counts.get(severity, 0) + 1
            )

        result = {
            "total_incidents": len(alerts),

            "most_affected_zone": max(
                zone_counts, key=zone_counts.get
            ),

            "most_reported_drone": max(
                drone_counts, key=drone_counts.get
            ),

            "zone_incident_counts": zone_counts,

            "drone_incident_counts": drone_counts,

            "severity_breakdown": severity_counts,

            "repeated_zones": {
                zone: count
                for zone, count in zone_counts.items()
                if count > 1
            },

            "repeated_drones": {
                drone: count
                for drone, count in drone_counts.items()
                if count > 1
            }
        }

        return json.dumps(result, indent=4)

    except Exception as e:
        return f"Incident analysis error: {str(e)}"


# ==========================================
# INITIALIZE AI MODEL
# ==========================================

llm = ChatOllama(
    model=MODEL_NAME,
    base_url=os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434"
    ),
    temperature=0
)

tools = [
    search_security_alerts,
    get_database_statistics,
    investigate_drone,
    detect_repeated_incidents
]

llm_with_tools = llm.bind_tools(tools)

tool_map = {
    item.name: item
    for item in tools
}


# ==========================================
# SYSTEM INSTRUCTIONS
# ==========================================

SYSTEM_PROMPT = """
You are an Advanced Drone Security Intelligence Agent.

Your responsibilities:

1. Analyze drone security incidents.
2. Investigate unauthorized entries.
3. Identify suspicious activities.
4. Detect repeated security incidents.
5. Investigate individual drones.
6. Analyze security zones.
7. Summarize high-severity alerts.
8. Generate evidence-based security reports.

RULES:

- Use available tools when database information is required.
- Never invent security incidents.
- Never claim an incident is verified without evidence.
- Distinguish detected activity from confirmed threats.
- Mention relevant drone IDs, zones and timestamps.
- Highlight repeated incidents and high-severity events.
- If records are unavailable, clearly state that.
- Present findings in structured, professional language.

Your objective is to function as a professional
security intelligence analyst.
"""


# ==========================================
# AGENT EXECUTION
# ==========================================

def ask_agent(question):

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=question)
    ]

    print("\nAnalyzing security query...\n")

    for step in range(5):

        response = llm_with_tools.invoke(messages)

        messages.append(response)

        if not response.tool_calls:
            return response.content

        for call in response.tool_calls:

            tool_name = call["name"]
            tool_args = call["args"]
            tool_id = call["id"]

            print(f"Executing tool: {tool_name}")

            result = tool_map[tool_name].invoke(
                tool_args
            )

            messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=tool_id
                )
            )

    return "Maximum tool execution steps reached."


# ==========================================
# INTERACTIVE TERMINAL
# ==========================================

def main():

    print("\n" + "=" * 55)
    print("ADVANCED DRONE SECURITY INTELLIGENCE AGENT")
    print("=" * 55)

    print("AI Model:", MODEL_NAME)
    print("Database:", SQLITE_PATH)
    print("Vector Store:", VECTOR_PATH)


    print("\nAgent is ready!")

    print("\nSuggested queries:")
    print("1. Show all high severity incidents.")
    print("2. Investigate DRONE_001.")
    print("3. Which security zone has repeated incidents?")
    print("4. Give me complete security statistics.")

    print("\nType 'exit' to stop.")

    while True:

        question = input(
            "\nSecurity Query: "
        ).strip()

        if question.lower() in ["exit", "quit"]:
            break

        if not question:
            continue

        answer = ask_agent(question)

        print("\n" + "=" * 55)
        print("SECURITY INTELLIGENCE REPORT")
        print("=" * 55)

        print(answer)


if __name__ == "__main__":
    try:
        main()
    finally:
        db.close()
        print("Closing Security Agent...")

