
import chromadb
from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage

# ==========================================
# DRONE SECURITY ANALYST AGENT
# ==========================================

DB_PATH = "data/chroma_db"
MODEL_NAME = "qwen3:4b"

print("Initializing Drone Security Analyst Agent...")

# Connect to ChromaDB
client = chromadb.PersistentClient(path=DB_PATH)

collections = client.list_collections()

if not collections:
    raise RuntimeError(
        "No ChromaDB collections found. Run vector_store.py first."
    )

# Select existing security alerts collection
collection_names = [
    c.name if hasattr(c, "name") else c
    for c in collections
]

collection_name = (
    "security_alerts"
    if "security_alerts" in collection_names
    else collection_names[0]
)

collection = client.get_collection(collection_name)

print(f"Connected to collection: {collection_name}")


# ==========================================
# TOOL 1: SEMANTIC SECURITY SEARCH
# ==========================================


@tool
def search_security_alerts(query: str) -> str:
    """Search security alerts with zone and severity filters."""

    try:
        query_lower = query.lower()

        # Detect zone filters
        zones = [
            "perimeter",
            "backyard",
            "garage",
            "main_gate"
        ]

        where_filter = None

        for zone in zones:
            if zone.replace("_", " ") in query_lower or zone in query_lower:
                where_filter = {"zone": zone}
                break

        # Detect severity filters
        if "high severity" in query_lower:
            severity_filter = {"severity": "HIGH"}

            if where_filter:
                where_filter = {
                    "$and": [where_filter, severity_filter]
                }
            else:
                where_filter = severity_filter

        results = collection.query(
            query_texts=[query],
            n_results=10,
            where=where_filter
        )

        documents = results.get("documents", [[]])[0]
        metadata = results.get("metadatas", [[]])[0]
        ids = results.get("ids", [[]])[0]

        if not documents:
            return "No matching security alerts found."

        output = []

        for i, document in enumerate(documents):
            output.append(
                f"Alert ID: {ids[i]}\n"
                f"Details: {document}\n"
                f"Metadata: {metadata[i]}"
            )

        return "\n\n".join(output)

    except Exception as e:
        return f"Search error: {str(e)}"

# ==========================================
# TOOL 2: DATABASE STATISTICS
# ==========================================

@tool
def get_database_statistics() -> str:
    """Get the total number of stored drone security alerts."""

    return (
        f"Total stored security records: "
        f"{collection.count()}"
    )


# ==========================================
# INITIALIZE OLLAMA MODEL
# ==========================================

llm = ChatOllama(
    model=MODEL_NAME,
    temperature=0
)

tools = [
    search_security_alerts,
    get_database_statistics
]

llm_with_tools = llm.bind_tools(tools)

tool_map = {tool.name: tool for tool in tools}


# ==========================================
# AGENT EXECUTION
# ==========================================

SYSTEM_PROMPT = """
You are an intelligent Drone Security Analyst Agent.

Your responsibilities:

1. Analyze drone security incidents.
2. Identify suspicious activities.
3. Investigate unauthorized entries.
4. Summarize high-severity alerts.
5. Identify repeated security incidents.
6. Provide clear and evidence-based responses.

Use the available tools whenever stored security
information is required.

Never invent security incidents or claim that an
incident is verified without supporting records.

Clearly distinguish detected activity from confirmed threats.
"""


def ask_agent(question):

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=question)
    ]

    print("\nAnalyzing security query...\n")

    for _ in range(5):

        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            return response.content

        for call in response.tool_calls:

            tool_name = call["name"]
            tool_args = call["args"]
            tool_id = call["id"]

            print(f"Executing tool: {tool_name}")

            result = tool_map[tool_name].invoke(tool_args)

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

    print("\n" + "=" * 45)
    print("DRONE SECURITY ANALYST AI AGENT")
    print("=" * 45)

    print("AI Model:", MODEL_NAME)
    print("Vector Database:", DB_PATH)

    print("\nAgent is ready!")
    print("Type 'exit' to stop.")

    while True:

        question = input("\nSecurity Query: ").strip()

        if question.lower() in ["exit", "quit"]:
            print("Closing Drone Security Agent...")
            break

        if not question:
            continue

        answer = ask_agent(question)

        print("\n" + "=" * 45)
        print("SECURITY ANALYSIS")
        print("=" * 45)

        print(answer)


if __name__ == "__main__":
    main()

