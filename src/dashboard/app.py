from streamlit_autorefresh import st_autorefresh
import plotly.graph_objects as go
import sqlite3
import json
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from src.database.db_manager import DatabaseManager

def load_database_data():

    db = DatabaseManager()

    try:
        statistics = db.get_statistics()
        telemetry = db.get_telemetry()
        detections = db.get_detections()
        alerts = db.get_alerts()

        return {
            "statistics": statistics,
            "telemetry": telemetry,
            "detections": detections,
            "alerts": alerts
        }

    finally:
        db.close()


# ==========================================
# DRONE SECURITY OPERATIONS CENTRE
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "drone_security.db"

st.set_page_config(
    page_title="Drone Security Operations Centre",
    page_icon="🛡️",
    layout="wide"
)
# ==========================================
# LIVE DASHBOARD AUTO REFRESH
# ==========================================

st_autorefresh(
    interval=5000,
    key="drone_dashboard_refresh"
)

data = load_database_data()

stats = data["statistics"]
telemetry = data["telemetry"]
detections = data["detections"]
alerts = data["alerts"]

# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
.main {
    background-color: #0e1117;
}
[data-testid="stMetric"] {
    background: #1c2533;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #344256;
}
h1, h2, h3 {
    color: #e6edf7;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# DATABASE CONNECTION
# ==========================================

@st.cache_data(ttl=5)
def load_data():

    if not DB_PATH.exists():
        return pd.DataFrame()

    connection = sqlite3.connect(DB_PATH)

    try:
        tables = pd.read_sql_query(
            "SELECT name FROM sqlite_master "
            "WHERE type='table'",
            connection
        )

        if "alerts" not in tables["name"].tolist():
            return pd.DataFrame()

        columns = pd.read_sql_query(
            "PRAGMA table_info(alerts)",
            connection
        )["name"].tolist()

        required = {
            "id", "frame_id", "drone_id",
            "zone", "severity", "reason", "timestamp"
        }

        if not required.issubset(columns):
            st.error(
                f"Unexpected alerts schema. "
                f"Available columns: {columns}"
            )
            return pd.DataFrame()

        return pd.read_sql_query(
            "SELECT id, frame_id, drone_id, zone, "
            "severity, reason, timestamp "
            "FROM alerts ORDER BY timestamp DESC",
            connection
        )

    finally:
        connection.close()
# ==========================================
# LOAD DRONE TELEMETRY
# ==========================================

@st.cache_data(ttl=5)
def load_telemetry():

    connection = sqlite3.connect(DB_PATH)

    try:
        telemetry = pd.read_sql_query("""
            SELECT
                id,
                drone_id,
                timestamp,
                latitude,
                longitude,
                altitude,
                zone,
                object_type,
                activity
            FROM telemetry
            ORDER BY id DESC
            LIMIT 500
        """, connection)

        return telemetry

    finally:
        connection.close()

df = load_data()


# ==========================================
# HEADER
# ==========================================

st.title("🛡️ DRONE SECURITY OPERATIONS CENTRE")

st.caption(
    "AI-powered drone surveillance and threat monitoring system"
)

st.divider()


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("CONTROL PANEL")

if st.sidebar.button("🔄 Refresh Dashboard"):
    st.cache_data.clear()
    st.rerun()

if df.empty:

    st.warning(
        "No security alerts found. "
        "Run your data ingestion module first."
    )

    st.stop()


df["severity"] = df["severity"].astype(str).str.upper()
df["zone"] = df["zone"].astype(str)
df["timestamp"] = pd.to_datetime(
    df["timestamp"], errors="coerce"
)

zones = sorted(df["zone"].dropna().unique())

selected_zones = st.sidebar.multiselect(
    "Select Security Zones",
    zones,
    default=zones
)

severities = sorted(df["severity"].dropna().unique())

selected_severities = st.sidebar.multiselect(
    "Select Severity",
    severities,
    default=severities
)


# ==========================================
# FILTER DATA
# ==========================================

filtered = df[
    df["zone"].isin(selected_zones)
    & df["severity"].isin(selected_severities)
].copy()


# ==========================================
# KEY PERFORMANCE INDICATORS
# ==========================================

total_alerts = len(filtered)

high_alerts = len(
    filtered[filtered["severity"] == "HIGH"]
)

medium_alerts = len(
    filtered[filtered["severity"] == "MEDIUM"]
)

low_alerts = len(
    filtered[filtered["severity"] == "LOW"]
)

unique_drones = filtered["drone_id"].nunique()

st.subheader("SECURITY OVERVIEW")

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Total Alerts", total_alerts)
c2.metric("High Severity", high_alerts)
c3.metric("Medium Severity", medium_alerts)
c4.metric("Low Severity", low_alerts)
c5.metric("Active Drone IDs", unique_drones)

st.divider()


# ==========================================
# CHART 1: SEVERITY DISTRIBUTION
# ==========================================

st.subheader("SECURITY ANALYTICS")

col1, col2 = st.columns(2)

with col1:

    severity_counts = (
        filtered["severity"]
        .value_counts()
        .rename_axis("Severity")
        .reset_index(name="Count")
    )

    fig = px.pie(
        severity_counts,
        names="Severity",
        values="Count",
        hole=0.55,
        title="Severity Distribution"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0e1117",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)


# ==========================================
# CHART 2: ZONE DISTRIBUTION
# ==========================================

with col2:

    zone_counts = (
        filtered["zone"]
        .value_counts()
        .reset_index()
    )

    zone_counts.columns = ["Zone", "Count"]

    fig = px.bar(
        zone_counts,
        x="Zone",
        y="Count",
        title="Security Alerts by Zone",
        text="Count"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0e1117",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)



# ==========================================
# LIVE DRONE TRACKING MAP
# ==========================================

st.divider()
st.subheader("📍 LIVE DRONE TRACKING")

telemetry = load_telemetry()

if telemetry.empty:

    st.warning("No drone telemetry records found.")

else:

    telemetry["latitude"] = pd.to_numeric(
        telemetry["latitude"], errors="coerce"
    )

    telemetry["longitude"] = pd.to_numeric(
        telemetry["longitude"], errors="coerce"
    )

    telemetry["altitude"] = pd.to_numeric(
        telemetry["altitude"], errors="coerce"
    )

    telemetry = telemetry.dropna(
        subset=["latitude", "longitude"]
    )

    map_df = telemetry[
        telemetry["zone"].isin(selected_zones)
    ].copy()

    if map_df.empty:

        st.warning("No GPS records for selected zones.")

    else:

        map_df = map_df.sort_values("id")

        # ==========================================
        # LATEST DRONE INFORMATION
        # ==========================================

        latest_info = (
            map_df.groupby("drone_id")
            .tail(1)
            .copy()
        )

        st.divider()
        st.subheader("📡 DRONE OPERATIONAL STATUS")

        latest_info["timestamp"] = pd.to_datetime(
            latest_info["timestamp"],
            errors="coerce"
        )

        current_time = pd.Timestamp.now()

        latest_info["last_seen_seconds"] = (
            current_time - latest_info["timestamp"]
        ).dt.total_seconds()

        def get_drone_status(seconds):

            if pd.isna(seconds):
                return "UNKNOWN"

            if seconds <= 30:
                return "ACTIVE"

            elif seconds <= 120:
                return "IDLE"

            return "OFFLINE"

        latest_info["status"] = (
            latest_info["last_seen_seconds"]
            .apply(get_drone_status)
        )

        active_count = (
            latest_info["status"] == "ACTIVE"
        ).sum()

        idle_count = (
            latest_info["status"] == "IDLE"
        ).sum()

        offline_count = (
            latest_info["status"] == "OFFLINE"
        ).sum()

        s1, s2, s3 = st.columns(3)

        s1.metric("🟢 Active Drones", int(active_count))
        s2.metric("🟡 Idle Drones", int(idle_count))
        s3.metric("🔴 Offline Drones", int(offline_count))

        st.dataframe(
            latest_info[
                ["drone_id", "zone", "activity",
                 "timestamp", "status"]
            ],
            hide_index=True,
            width="stretch"
        )

        # ==========================================
        # LIVE DRONE INFORMATION PANEL
        # ==========================================

        st.divider()
        st.subheader("🚁 LIVE DRONE INFORMATION")

        for _, drone in latest_info.iterrows():

            st.markdown(
                f"### Drone ID: {drone['drone_id']}"
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Latitude",
                f"{drone['latitude']:.6f}"
            )

            c2.metric(
                "Longitude",
                f"{drone['longitude']:.6f}"
            )

            c3.metric(
                "Altitude",
                f"{drone['altitude']:.2f} m"
            )

            c4.metric(
                "Security Zone",
                str(drone["zone"])
            )

            st.write(
                "**Current Activity:**",
                str(drone["activity"])
            )

            st.write(
                "**Detected Object:**",
                str(drone["object_type"])
            )

            st.write(
                "**Last Updated:**",
                str(drone["timestamp"])
            )

        # ==========================================
        # DRONE MOVEMENT MAP
        # ==========================================

        fig = go.Figure()

        for drone_id in map_df["drone_id"].dropna().unique():

            drone_data = map_df[
                map_df["drone_id"] == drone_id
            ]

            fig.add_trace(
                go.Scattermap(
                    lat=drone_data["latitude"],
                    lon=drone_data["longitude"],
                    mode="lines+markers",
                    name=f"Drone {drone_id}",
                    marker=dict(size=11),
                    line=dict(width=3),
                    text=(
                        "Zone: " + drone_data["zone"].astype(str)
                        + "<br>Activity: "
                        + drone_data["activity"].astype(str)
                        + "<br>Object: "
                        + drone_data["object_type"].astype(str)
                        + "<br>Altitude: "
                        + drone_data["altitude"].astype(str)
                        + " m"
                    ),
                    hovertemplate="%{text}<extra></extra>"
                )
            )

        # Latest positions

        latest = (
            map_df.groupby("drone_id")
            .tail(1)
        )

        fig.add_trace(
            go.Scattermap(
                lat=latest["latitude"],
                lon=latest["longitude"],
                mode="markers+text",
                name="Latest Position",
                marker=dict(size=20, color="red"),
                text=latest["drone_id"],
                textposition="top right"
            )
        )

        # Map layout

        fig.update_layout(
            map=dict(
                style="open-street-map",
                center=dict(
                    lat=map_df["latitude"].mean(),
                    lon=map_df["longitude"].mean()
                ),
                zoom=15
            ),
            template="plotly_dark",
            paper_bgcolor="#0e1117",
            font_color="white",
            height=600,
            margin=dict(l=0, r=0, t=30, b=0)
        )

        st.plotly_chart(
            fig,
            use_container_width="stretch"
        )

        st.success(
            f"Displaying {len(map_df)} telemetry records "
            f"across {map_df['drone_id'].nunique()} drone(s)."
        )



# ==========================================
# CHART 3: INCIDENT TIMELINE
# ==========================================

st.subheader("INCIDENT TIMELINE")

timeline = (
    filtered.dropna(subset=["timestamp"])
    .groupby(
        pd.Grouper(key="timestamp", freq="1h")
    )
    .size()
    .reset_index(name="Alerts")
)

if not timeline.empty:

    fig = px.line(
        timeline,
        x="timestamp",
        y="Alerts",
        markers=True,
        title="Security Incidents Over Time"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0e1117",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)


# ==========================================
# SECURITY ALERT TABLE
# ==========================================

st.divider()

st.subheader("🚨 SECURITY INCIDENT RECORDS")

display_df = filtered.copy()

display_df["timestamp"] = (
    display_df["timestamp"].astype(str)
)

st.dataframe(
    display_df,
    width="stretch",
    hide_index=True
)


# ==========================================
# AI SECURITY SUMMARY
# ==========================================

st.divider()

st.subheader("🤖 AI SECURITY ANALYSIS")

if st.button("Generate Security Summary"):

    try:

        from langchain_ollama import ChatOllama
        from langchain_core.messages import HumanMessage

        model = ChatOllama(
            model="qwen3:4b",
            temperature=0
        )

        records = filtered[
            [
                "id", "drone_id", "zone",
                "severity", "reason", "timestamp"
            ]
        ].to_dict(orient="records")

        prompt = f"""
        Analyze these drone security alert records.

        Total records: {len(records)}

        Records:
        {json.dumps(records, default=str)}

        Provide:
        1. Security incident summary.
        2. Most affected zone.
        3. Repeated suspicious activities.
        4. Severity assessment.
        5. Recommended investigation steps.

        Do not claim that detected activity is a
        confirmed threat without verification.
        """

        with st.spinner("Analyzing security incidents..."):

            response = model.invoke(
                [HumanMessage(content=prompt)]
            )

        st.markdown(response.content)

    except Exception as e:

        st.error(f"AI analysis failed: {e}")

# ==========================================
# AI SECURITY ANALYST CHAT
# ==========================================

st.divider()

st.subheader("🤖 AI SECURITY ANALYST")
st.caption(
    "Ask questions about drone activity, security alerts, "
    "suspicious incidents and threat patterns."
)

# Load the agent only once
@st.cache_resource
def get_security_agent():
    from src.agent.security_agent import ask_agent
    return ask_agent


# Initialize conversation history
if "security_chat_history" not in st.session_state:
    st.session_state.security_chat_history = []

# Display previous conversation
for message in st.session_state.security_chat_history:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# Chat input
user_query = st.chat_input(
    "Ask your AI security analyst..."
)

if user_query:

    # Display user message
    st.session_state.security_chat_history.append({
        "role": "user",
        "content": user_query
    })

    with st.chat_message("user"):
        st.markdown(user_query)

    # Generate AI response
    with st.chat_message("assistant"):

        with st.spinner("Analyzing security intelligence..."):

            try:
                agent = get_security_agent()
                answer = agent(user_query)

                if not isinstance(answer, str):
                    answer = str(answer)

                st.markdown(answer)

            except Exception as e:

                answer = (
                    f"Unable to process security query: {str(e)}"
                )

                st.error(answer)

    # Save response
    st.session_state.security_chat_history.append({
        "role": "assistant",
        "content": answer
    })


# Clear conversation
if st.button("🗑️ Clear Chat"):
    st.session_state.security_chat_history = []
    st.rerun()



# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Drone Security Analyst Agent | "
    "YOLOv8 | BLIP | ChromaDB | Ollama | Streamlit"
)
