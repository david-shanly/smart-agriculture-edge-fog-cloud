import os
import time
import json
import threading
import logging
from typing import Dict, Any, List
from flask import Flask, request, jsonify
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [FogNode] %(message)s")
logger = logging.getLogger("FogNode")

app = Flask(__name__)

CLOUD_URL = os.getenv("CLOUD_URL", "http://cloud-server:5000")
CLOUD_SYNC_INTERVAL_SEC = float(os.getenv("CLOUD_SYNC_INTERVAL_SEC", "15.0"))

lock = threading.Lock()

# Regional State and Actuations
zone_states: Dict[str, Dict[str, Any]] = {}
actuation_log: List[Dict[str, Any]] = []
anomalies_buffer: List[Dict[str, Any]] = []
metrics = {
    "anomalies_received": 0,
    "summaries_received": 0,
    "actuations_triggered": 0,
    "cloud_sync_count": 0
}

def evaluate_actuation_rules(zone_id: str, trigger_source: str, context: Dict[str, Any]):
    """
    Fog-level autonomous actuation decision engine.
    Controls local farm hardware (valves, pumps, misters, anti-frost heating)
    near the field without depending on Cloud connectivity.
    """
    state = zone_states.setdefault(zone_id, {
        "zone_id": zone_id,
        "irrigation_active": False,
        "misting_active": False,
        "frost_heater_active": False,
        "last_summary": None,
        "health_score": 100
    })

    action = None
    reason = ""

    # Check context
    anomaly_type = context.get("anomaly_type")
    avg_moisture = context.get("avg_soil_moisture")
    avg_temp = context.get("avg_soil_temp")

    if anomaly_type == "SOIL_DROUGHT_CRITICAL" or (avg_moisture is not None and avg_moisture < 20.0):
        if not state["irrigation_active"]:
            state["irrigation_active"] = True
            action = "VALVE_OPEN_IRRIGATION_PUMP_HIGH"
            reason = f"Soil moisture critically low ({avg_moisture if avg_moisture else 'anomaly'}%). Starting automated pump."

    elif anomaly_type == "HEAT_STRESS_WARNING" or (avg_temp is not None and avg_temp > 38.0):
        if not state["misting_active"]:
            state["misting_active"] = True
            action = "ACTIVATE_CANOPY_MISTING_SYSTEM"
            reason = "High thermal stress detected. Cooling canopy."

    elif anomaly_type == "FROST_WARNING" or (avg_temp is not None and avg_temp < 5.0):
        if not state["frost_heater_active"]:
            state["frost_heater_active"] = True
            action = "START_UNDERGROUND_SOIL_HEATERS"
            reason = "Frost boundary breached. Safeguarding root zone."

    elif anomaly_type == "SOIL_WATERLOGGING" or (avg_moisture is not None and avg_moisture > 65.0):
        if state["irrigation_active"]:
            state["irrigation_active"] = False
            action = "VALVE_CLOSE_IRRIGATION_PUMP"
            reason = "Moisture replenished to optimal range. Shutting off pump."

    if action:
        record = {
            "timestamp": time.time(),
            "zone_id": zone_id,
            "action": action,
            "reason": reason,
            "trigger_source": trigger_source
        }
        actuation_log.append(record)
        metrics["actuations_triggered"] += 1
        if len(actuation_log) > 50:
            actuation_log.pop(0)
        logger.info(f"⚡ [FOG ACTUATION] Zone '{zone_id}' -> {action} | Reason: {reason}")

@app.route("/api/v1/fog/anomaly", methods=["POST"])
def receive_anomaly():
    data = request.get_json(force=True)
    with lock:
        metrics["anomalies_received"] += 1
        anomalies_buffer.append(data)
        if len(anomalies_buffer) > 100:
            anomalies_buffer.pop(0)

        zone_id = data.get("zone_id", "Zone-Default")
        evaluate_actuation_rules(zone_id, trigger_source="EDGE_ANOMALY_EVENT", context=data)

    return jsonify({"status": "ANOMALY_RECORDED_AND_EVALUATED"}), 200

@app.route("/api/v1/fog/summary", methods=["POST"])
def receive_summary():
    data = request.get_json(force=True)
    with lock:
        metrics["summaries_received"] += 1
        zone_id = data.get("zone_id", "Zone-Default")
        st = zone_states.setdefault(zone_id, {
            "zone_id": zone_id,
            "irrigation_active": False,
            "misting_active": False,
            "frost_heater_active": False,
            "last_summary": None,
            "health_score": 100
        })
        st["last_summary"] = data

        # Calculate simple regional crop health index (0-100)
        moisture = data.get("avg_soil_moisture", 40.0)
        health = 100
        if moisture < 25.0:
            health -= (25.0 - moisture) * 3
        elif moisture > 80.0:
            health -= (moisture - 80.0) * 2
        st["health_score"] = max(10, min(100, int(health)))

        evaluate_actuation_rules(zone_id, trigger_source="EDGE_PERIODIC_SUMMARY", context=data)

    return jsonify({"status": "SUMMARY_INGESTED"}), 200

def cloud_sync_worker():
    """
    Fog-to-Cloud periodic synchronization.
    Sends high-level farm health, actuator logs, and aggregated metrics to Cloud.
    """
    while True:
        time.sleep(CLOUD_SYNC_INTERVAL_SEC)
        with lock:
            if not zone_states:
                continue
            
            payload = {
                "fog_node_id": "Fog-Regional-Gateway-01",
                "timestamp": time.time(),
                "zones": dict(zone_states),
                "recent_actuations": list(actuation_log[-10:]),
                "metrics": dict(metrics)
            }

        try:
            resp = requests.post(f"{CLOUD_URL}/api/v1/cloud/telemetry", json=payload, timeout=5.0)
            if resp.status_code == 200:
                with lock:
                    metrics["cloud_sync_count"] += 1
                logger.info("[FOG->CLOUD] Aggregated farm health synced to central Cloud.")
        except Exception as e:
            logger.error(f"Failed to sync telemetry to Cloud: {e}")

@app.route("/", methods=["GET"])
def fog_index():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Fog Regional Gateway (Port 5002) - Smart Agriculture</title>
        <meta charset="utf-8">
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background: #f1f5f9; color: #0f172a; padding: 32px 16px; margin: 0; }
            .container { max-width: 760px; margin: 0 auto; }
            .card { background: #ffffff; border-radius: 12px; padding: 32px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.07), 0 2px 4px -2px rgba(0,0,0,0.05); border: 1px solid #e2e8f0; }
            .badge { background: #dcfce7; color: #15803d; padding: 5px 14px; border-radius: 9999px; font-size: 12px; font-weight: 700; display: inline-block; margin-bottom: 14px; border: 1px solid #bbf7d0; letter-spacing: 0.5px; }
            h1 { margin: 0 0 10px 0; font-size: 24px; color: #0f172a; font-weight: 800; }
            p { color: #334155; line-height: 1.6; font-size: 14px; margin: 8px 0; }
            .flow { background: #f8fafc; border-radius: 8px; padding: 14px; margin: 18px 0; border: 1px dashed #cbd5e1; font-size: 13px; font-family: 'Consolas', monospace; color: #0369a1; font-weight: 600; }
            .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin: 18px 0; }
            .stat-box { background: #f8fafc; padding: 16px; border-radius: 8px; border: 1px solid #e2e8f0; text-align: left; }
            .stat-box .val { font-size: 22px; font-weight: 800; color: #059669; }
            .stat-box .lbl { font-size: 11px; color: #64748b; text-transform: uppercase; font-weight: 700; margin-top: 4px; letter-spacing: 0.5px; }
            .live-panel { background: #f8fafc; border-radius: 8px; padding: 16px; margin: 18px 0; border: 1px solid #e2e8f0; }
            .live-title { font-size: 12px; color: #0284c7; font-weight: 800; text-transform: uppercase; margin-bottom: 10px; display: flex; align-items: center; gap: 8px; letter-spacing: 0.5px; }
            .pulse { width: 9px; height: 9px; background: #16a34a; border-radius: 50%; display: inline-block; animation: pulse 1.5s infinite; }
            @keyframes pulse { 0% { opacity: 1; transform: scale(1); } 50% { opacity: 0.4; transform: scale(1.3); } 100% { opacity: 1; transform: scale(1); } }
            .telemetry-row { font-family: 'Consolas', monospace; font-size: 13px; color: #1e293b; line-height: 1.6; }
            .btn { display: inline-block; background: #16a34a; color: #ffffff; font-weight: 700; padding: 12px 24px; border-radius: 8px; text-decoration: none; margin-top: 14px; font-size: 14px; box-shadow: 0 2px 4px rgba(22,163,74,0.25); transition: background 0.15s ease; }
            .btn:hover { background: #15803d; }
            .links { margin-top: 24px; border-top: 1px solid #e2e8f0; padding-top: 14px; font-size: 13px; color: #64748b; }
            .links a { color: #2563eb; text-decoration: none; margin-right: 16px; font-weight: 600; }
            .links a:hover { text-decoration: underline; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="card">
                <span class="badge">● DOCKER CONTAINER ACTIVE</span>
                <h1>🌿 Fog Regional Gateway (Port 5002)</h1>
                <p><strong>Where Data Comes From:</strong> Ingesting 5-second compressed zone summaries and instant hazard alerts from the <strong><code>agri-edge-node:5001</code></strong> container.</p>
                
                <div class="flow">
                    [agri-sensor-generator] ➔ [agri-edge-node :5001] ➔ [agri-fog-node :5002] (YOU ARE HERE) ➔ [agri-cloud-server :5000]
                </div>

                <div class="grid">
                    <div class="stat-box">
                        <div class="val" id="cnt-summaries">Loading...</div>
                        <div class="lbl">Summaries Ingested</div>
                    </div>
                    <div class="stat-box">
                        <div class="val" id="cnt-actuations" style="color: #0284c7;">Loading...</div>
                        <div class="lbl">Actuations Triggered</div>
                    </div>
                    <div class="stat-box">
                        <div class="val" id="cnt-syncs" style="color: #b45309;">Loading...</div>
                        <div class="lbl">Cloud Sync Batches</div>
                    </div>
                </div>

                <div class="live-panel">
                    <div class="live-title"><span class="pulse"></span> Latest Autonomous Field Hardware Actuation</div>
                    <div class="telemetry-row" id="live-actuator">Waiting for actuation event...</div>
                </div>

                <p><strong>What This Fog Container Does:</strong></p>
                <p>• Autonomous Field Control: Commands high-pressure irrigation pumps, heaters, and misters near the field without depending on Cloud connectivity.<br>
                   • Multi-Zone Health Scoring: Continuously grades farm health (0–100) across Greenhouse, Orchard, Wheat, and Vineyard.<br>
                   • Periodic Cloud Sync: Pushes aggregated status to Cloud every 15 seconds.</p>

                <a href="http://localhost:5000" class="btn">👉 Open Main Web Dashboard (Port 5000)</a>

                <div class="links">
                    <strong>Direct APIs:</strong>
                    <a href="/api/v1/fog/status">/api/v1/fog/status</a>
                </div>
            </div>
        </div>

        <script>
            async function updateFogUI() {
                try {
                    const res = await fetch('/api/v1/fog/status');
                    if (res.ok) {
                        const data = await res.json();
                        const m = data.metrics || {};
                        document.getElementById('cnt-summaries').innerText = (m.summaries_received || 0).toLocaleString();
                        document.getElementById('cnt-actuations').innerText = (m.actuations_triggered || 0).toLocaleString();
                        document.getElementById('cnt-syncs').innerText = (m.cloud_sync_count || 0).toLocaleString();

                        const acts = data.recent_actuations || [];
                        if (acts.length > 0) {
                            const last = acts[acts.length - 1];
                            document.getElementById('live-actuator').innerHTML = 
                                `<strong>Zone:</strong> <span style="color:#0284c7">${last.zone_id}</span> | ` +
                                `<strong>Command:</strong> <span style="color:#059669; font-weight:bold;">${last.action}</span> | ` +
                                `<strong>Reason:</strong> ${last.reason}`;
                        }
                    }
                } catch(e) {}
            }
            setInterval(updateFogUI, 2000);
            updateFogUI();
        </script>
    </body>
    </html>
    """, 200

@app.route("/api/v1/fog/status", methods=["GET"])
def get_fog_status():
    with lock:
        return jsonify({
            "node": "Fog-Regional-Gateway-01",
            "layer": "Fog",
            "metrics": metrics,
            "zone_states": zone_states,
            "recent_actuations": actuation_log[-10:],
            "buffered_anomalies_count": len(anomalies_buffer)
        }), 200

if __name__ == "__main__":
    t = threading.Thread(target=cloud_sync_worker, daemon=True)
    t.start()
    logger.info("Starting Fog Node on port 5002...")
    app.run(host="0.0.0.0", port=5002, debug=False, threaded=True)
