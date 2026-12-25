import time
import random
import os
import requests
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [SensorSim] %(message)s")

EDGE_URL = os.getenv("EDGE_URL", "http://edge-node:5001")
INTERVAL = float(os.getenv("SAMPLE_INTERVAL", "2.0"))

ZONES = [
    {"zone_id": "Zone-A-Greenhouse", "sensor_count": 3, "base_moisture": 45.0, "base_temp": 24.0, "base_humidity": 70.0},
    {"zone_id": "Zone-B-Orchard", "sensor_count": 3, "base_moisture": 35.0, "base_temp": 28.0, "base_humidity": 55.0},
    {"zone_id": "Zone-C-WheatField", "sensor_count": 4, "base_moisture": 25.0, "base_temp": 31.0, "base_humidity": 40.0},
    {"zone_id": "Zone-D-Vineyard", "sensor_count": 2, "base_moisture": 30.0, "base_temp": 29.0, "base_humidity": 50.0},
]

def generate_sensors():
    sensors = []
    for zone in ZONES:
        for i in range(1, zone["sensor_count"] + 1):
            sensors.append({
                "sensor_id": f"SN-{zone['zone_id'][:6]}-{i:02d}",
                "zone_id": zone["zone_id"],
                "base_moisture": zone["base_moisture"],
                "base_temp": zone["base_temp"],
                "base_humidity": zone["base_humidity"],
                "battery": 100.0,
                # Dynamic state for gradual drift and anomaly injection
                "current_moisture": zone["base_moisture"],
                "anomaly_timer": random.randint(10, 30),
                "is_anomalous": False
            })
    return sensors

def main():
    logging.info(f"Starting Smart Farm Sensor Simulator. Target Edge URL: {EDGE_URL}")
    sensors = generate_sensors()
    total_sent = 0

    while True:
        for s in sensors:
            # Check for simulated anomaly cycle
            s["anomaly_timer"] -= 1
            if s["anomaly_timer"] <= 0:
                s["is_anomalous"] = not s["is_anomalous"]
                s["anomaly_timer"] = random.randint(5, 12) if s["is_anomalous"] else random.randint(15, 35)
                if s["is_anomalous"]:
                    anomaly_type = random.choice(["DROUGHT_CRITICAL", "HEAT_STRESS", "FROST_WARNING", "OVERWATERING"])
                    s["anomaly_kind"] = anomaly_type
                    logging.warning(f"Injecting anomaly '{anomaly_type}' on Sensor {s['sensor_id']} ({s['zone_id']})")
                else:
                    logging.info(f"Sensor {s['sensor_id']} returning to normal operation.")

            # Calculate reading values
            if s["is_anomalous"]:
                if s.get("anomaly_kind") == "DROUGHT_CRITICAL":
                    moisture = max(5.0, round(random.uniform(8.0, 18.0), 2))
                    soil_temp = round(random.uniform(32.0, 39.0), 2)
                    air_temp = round(random.uniform(34.0, 42.0), 2)
                    air_hum = round(random.uniform(10.0, 20.0), 2)
                elif s.get("anomaly_kind") == "HEAT_STRESS":
                    moisture = round(random.uniform(22.0, 30.0), 2)
                    soil_temp = round(random.uniform(39.0, 44.0), 2)
                    air_temp = round(random.uniform(43.0, 48.0), 2)
                    air_hum = round(random.uniform(15.0, 28.0), 2)
                elif s.get("anomaly_kind") == "FROST_WARNING":
                    moisture = round(random.uniform(35.0, 50.0), 2)
                    soil_temp = round(random.uniform(1.0, 4.5), 2)
                    air_temp = round(random.uniform(-2.0, 3.0), 2)
                    air_hum = round(random.uniform(80.0, 95.0), 2)
                else: # OVERWATERING
                    moisture = round(random.uniform(88.0, 96.0), 2)
                    soil_temp = round(random.uniform(20.0, 25.0), 2)
                    air_temp = round(random.uniform(22.0, 27.0), 2)
                    air_hum = round(random.uniform(85.0, 98.0), 2)
            else:
                # Normal operational jitter
                moisture = round(s["base_moisture"] + random.uniform(-2.5, 2.5), 2)
                soil_temp = round(s["base_temp"] + random.uniform(-1.5, 1.5), 2)
                air_temp = round(s["base_temp"] + random.uniform(-2.0, 3.0), 2)
                air_hum = round(s["base_humidity"] + random.uniform(-3.0, 3.0), 2)

            s["battery"] = max(10.0, round(s["battery"] - random.uniform(0.001, 0.005), 2))

            payload = {
                "sensor_id": s["sensor_id"],
                "zone_id": s["zone_id"],
                "timestamp": time.time(),
                "soil_moisture": moisture,
                "soil_temperature": soil_temp,
                "air_temperature": air_temp,
                "air_humidity": air_hum,
                "battery_level": s["battery"]
            }

            try:
                resp = requests.post(f"{EDGE_URL}/api/v1/sensors/reading", json=payload, timeout=2.0)
                if resp.status_code == 200:
                    total_sent += 1
                else:
                    logging.warning(f"Edge returned status {resp.status_code}")
            except Exception as e:
                logging.debug(f"Failed to post to edge: {e}")

        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
