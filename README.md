
# Drone Security Analyst Agent

An AI-powered drone surveillance and threat monitoring system designed to detect suspicious activities, analyze security threats, and monitor drone operations.

## Features
- Drone telemetry ingestion
- YOLO-based object detection
- BLIP image captioning
- Suspicious activity detection
- Security alert generation
- SQLite database integration
- Semantic search
- Interactive Streamlit dashboard
- Drone tracking and security analytics

## Tech Stack
- Python
- YOLOv8
- BLIP
- SQLite
- Streamlit
- OpenCV
- Pandas

## Project Structure
```text
Drone-Security-Analyst-Agent/
├── data/
├── src/
│   ├── agent/
│   ├── alerts/
│   ├── analysis/
│   ├── dashboard/
│   ├── database/
│   ├── ingestion/
│   └── vision/
├── requirements.txt
└── README.md
```

## Installation

```bash
git clone https://github.com/Sanzil007/Drone-Security-Analyst-Agent.git

cd Drone-Security-Analyst-Agent

python3 -m venv .venv

source .venv/bin/activate

pip install -r requirements.txt
```

## Run Data Ingestion

```bash
python -m src.database.data_ingestion
```

## Run Dashboard

```bash
streamlit run src/dashboard/app.py
```

## Developer
Sanzil Lazarus
