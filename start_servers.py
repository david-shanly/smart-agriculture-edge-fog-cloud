"""
Smart Agriculture Long-Running Background Server Launcher
Runs Cloud (5000), Fog (5002), Edge (5001), and Sensor Generator.
"""

import sys
import os
import time
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def main():
    print("=" * 70)
    print("  LAUNCHING SMART AGRICULTURE EDGE-FOG-CLOUD SERVICES")
    print("=" * 70)

    env = os.environ.copy()
    env["PYTHONPATH"] = BASE_DIR

    # 1. Cloud Server (5000)
    print("[1/4] Starting Cloud Analytics Server (http://localhost:5000)...")
    cloud_env = env.copy()
    cloud_env["EDGE_URL"] = "http://127.0.0.1:5001"
    cloud_env["FOG_URL"] = "http://127.0.0.1:5002"
    p_cloud = subprocess.Popen([sys.executable, "cloud_service.py"], cwd=os.path.join(BASE_DIR, "cloud"), env=cloud_env)
    time.sleep(1.5)

    # 2. Fog Gateway (5002)
    print("[2/4] Starting Fog Regional Gateway (http://localhost:5002)...")
    fog_env = env.copy()
    fog_env["CLOUD_URL"] = "http://127.0.0.1:5000"
    p_fog = subprocess.Popen([sys.executable, "fog_service.py"], cwd=os.path.join(BASE_DIR, "fog"), env=fog_env)
    time.sleep(1.5)

    # 3. Edge Computing Node (5001)
    print("[3/4] Starting Edge Computing Node (http://localhost:5001)...")
    edge_env = env.copy()
    edge_env["FOG_URL"] = "http://127.0.0.1:5002"
    edge_env["CLOUD_URL"] = "http://127.0.0.1:5000"
    edge_env["SUMMARY_INTERVAL_SEC"] = "6.0"
    p_edge = subprocess.Popen([sys.executable, "edge_service.py"], cwd=os.path.join(BASE_DIR, "edge"), env=edge_env)
    time.sleep(1.5)

    # 4. Sensor Generator
    print("[4/4] Starting Simulated Farm Sensors (Zone A, B, C, D)...")
    sensor_env = env.copy()
    sensor_env["EDGE_URL"] = "http://127.0.0.1:5001"
    sensor_env["SAMPLE_INTERVAL"] = "1.5"
    p_sensor = subprocess.Popen([sys.executable, "generator.py"], cwd=os.path.join(BASE_DIR, "sensor_generator"), env=sensor_env)

    print("\n" + "=" * 70)
    print("  ALL SERVICES RUNNING CONTINUOUSLY")
    print("=" * 70)
    print("  Cloud Dashboard:    http://localhost:5000")
    print("  Edge Node API:      http://localhost:5001/api/v1/edge/status")
    print("  Fog Gateway API:    http://localhost:5002/api/v1/fog/status")
    print("=" * 70)
    print("Streaming real-time telemetry from farm sensors...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping services...")
        p_sensor.terminate()
        p_edge.terminate()
        p_fog.terminate()
        p_cloud.terminate()

if __name__ == "__main__":
    main()
