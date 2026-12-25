import os
import time
import json
import logging
from typing import Dict, Any, List
from flask import Flask, request, jsonify, send_from_directory
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [CloudServer] %(message)s")
logger = logging.getLogger("CloudServer")

app = Flask(__name__, static_folder="static")

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

EDGE_URL = os.getenv("EDGE_URL", "http://edge-node:5001")
FOG_URL = os.getenv("FOG_URL", "http://fog-node:5002")

# Master Central Storage
historical_telemetry: List[Dict[str, Any]] = []
latest_fog_sync: Dict[str, Any] = {}
metrics = {
    "total_sync_batches_received": 0,
    "cdn_origin_requests": 0
}

# Master CDN Content Database (Origin Store)
CROP_REPORTS = {
    "wheat": {
        "crop": "Winter Wheat (Zone-C)",
        "growth_stage": "Tillering to Stem Elongation",
        "optimal_soil_moisture_range": "25% - 35%",
        "optimal_temp_range": "15°C - 24°C",
        "fertilizer_recommendation": "Nitrogen top-dressing scheduled in 4 days if rainfall < 5mm",
        "fungicide_risk": "LOW",
        "last_updated": "2026-09-08 06:00:00 UTC"
    },
    "vineyard": {
        "crop": "Cabernet Sauvignon Vines (Zone-D)",
        "growth_stage": "Veraison (Grape Ripening)",
        "optimal_soil_moisture_range": "20% - 30%",
        "optimal_temp_range": "20°C - 28°C",
        "fertilizer_recommendation": "Potassium foliar spray recommended for sugar accumulation",
        "fungicide_risk": "MEDIUM - Mildew alert if humidity exceeds 75%",
        "last_updated": "2026-09-08 06:00:00 UTC"
    },
    "greenhouse": {
        "crop": "Hydroponic Tomatoes (Zone-A)",
        "growth_stage": "Fruit Bearing",
        "optimal_soil_moisture_range": "40% - 55%",
        "optimal_temp_range": "22°C - 26°C",
        "fertilizer_recommendation": "Maintain EC 2.4 mS/cm and pH 5.8",
        "fungicide_risk": "LOW",
        "last_updated": "2026-09-08 06:00:00 UTC"
    },
    "orchard": {
        "crop": "Apple Orchard (Zone-B)",
        "growth_stage": "Fruit Development",
        "optimal_soil_moisture_range": "30% - 40%",
        "optimal_temp_range": "18°C - 26°C",
        "fertilizer_recommendation": "Calcium spray to prevent bitter pit",
        "fungicide_risk": "LOW",
        "last_updated": "2026-09-08 06:00:00 UTC"
    }
}

WEATHER_FORECAST = {
    "region": "Midwest Agri-Zone Delta",
    "forecast_period": "Next 7 Days",
    "summary": "Warm dry spell with potential evening convective showers on Day 3",
    "daily": [
        {"day": "Today", "max_temp": 31, "min_temp": 18, "precipitation_prob": 10, "evapotranspiration_mm": 5.2},
        {"day": "Tomorrow", "max_temp": 33, "min_temp": 19, "precipitation_prob": 15, "evapotranspiration_mm": 5.8},
        {"day": "Day 3", "max_temp": 28, "min_temp": 16, "precipitation_prob": 65, "evapotranspiration_mm": 3.1},
        {"day": "Day 4", "max_temp": 26, "min_temp": 14, "precipitation_prob": 20, "evapotranspiration_mm": 4.0},
        {"day": "Day 5", "max_temp": 27, "min_temp": 15, "precipitation_prob": 5, "evapotranspiration_mm": 4.5},
        {"day": "Day 6", "max_temp": 29, "min_temp": 17, "precipitation_prob": 10, "evapotranspiration_mm": 4.8},
        {"day": "Day 7", "max_temp": 30, "min_temp": 18, "precipitation_prob": 10, "evapotranspiration_mm": 5.0}
    ],
    "last_updated": "2026-09-08 05:30:00 UTC"
}

@app.route("/api/v1/cloud/telemetry", methods=["POST"])
def receive_telemetry():
    global latest_fog_sync
    data = request.get_json(force=True)
    latest_fog_sync = data
    historical_telemetry.append(data)
    if len(historical_telemetry) > 200:
        historical_telemetry.pop(0)

    metrics["total_sync_batches_received"] += 1
    logger.info(f"[CLOUD INGESTION] Received regional summary from {data.get('fog_node_id')}")
    return jsonify({"status": "CENTRAL_STORAGE_ACKNOWLEDGED"}), 200

# CDN Origin Endpoints (Origin Server)
@app.route("/api/v1/cloud/crop-report", methods=["GET"])
def get_crop_report():
    metrics["cdn_origin_requests"] += 1
    crop = request.args.get("crop", "wheat").lower()
    report = CROP_REPORTS.get(crop, CROP_REPORTS["wheat"])
    # Simulate realistic Cloud WAN response latency (~60-90ms)
    time.sleep(0.06)
    return jsonify(report), 200

@app.route("/api/v1/cloud/weather-forecast", methods=["GET"])
def get_weather_forecast():
    metrics["cdn_origin_requests"] += 1
    # Simulate realistic Cloud WAN response latency (~60-90ms)
    time.sleep(0.06)
    return jsonify(WEATHER_FORECAST), 200

@app.route("/api/v1/cloud/overview", methods=["GET"])
def get_overview():
    """
    Fetches real-time status across Edge, Fog, and Cloud layers for the dashboard.
    """
    edge_status = None
    fog_status = None

    try:
        r_edge = requests.get(f"{EDGE_URL}/api/v1/edge/status", timeout=1.5)
        if r_edge.status_code == 200:
            edge_status = r_edge.json()
    except Exception as e:
        edge_status = {"error": str(e)}

    try:
        r_fog = requests.get(f"{FOG_URL}/api/v1/fog/status", timeout=1.5)
        if r_fog.status_code == 200:
            fog_status = r_fog.json()
    except Exception as e:
        fog_status = {"error": str(e)}

    return jsonify({
        "cloud": {
            "node": "Cloud-Central-Analytics-01",
            "metrics": metrics,
            "latest_fog_sync": latest_fog_sync,
            "historical_records_count": len(historical_telemetry)
        },
        "fog": fog_status,
        "edge": edge_status
    }), 200

# Web Dashboard UI Routes
@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/<path:path>")
def static_files(path):
    return send_from_directory("static", path)

if __name__ == "__main__":
    logger.info("Starting Cloud Server on port 5000...")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
