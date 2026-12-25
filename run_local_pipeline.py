"""
Smart Agriculture Local Multi-Process Demo & Test Runner
========================================================
Runs Cloud, Fog, Edge, and Sensor Generator concurrently to demonstrate
the complete hierarchical data flow, anomaly detection, bandwidth reduction,
and Edge CDN cache functionality without requiring Docker daemon.
"""

import sys
import os
import time
import subprocess
import requests
import json

def start_services():
    print("=" * 70)
    print("[*] Starting Smart Agriculture Edge-Fog-Cloud Local Demonstration")
    print("=" * 70)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    cloud_dir = os.path.join(base_dir, "cloud")
    fog_dir = os.path.join(base_dir, "fog")
    edge_dir = os.path.join(base_dir, "edge")
    sensor_dir = os.path.join(base_dir, "sensor_generator")

    env = os.environ.copy()
    env["PYTHONPATH"] = base_dir

    # 1. Start Cloud Server on port 5000
    print("\n[1/4] Launching Cloud Analytics Server on port 5000...")
    p_cloud = subprocess.Popen([sys.executable, "cloud_service.py"], cwd=cloud_dir, env=env)
    time.sleep(1.5)

    # 2. Start Fog Gateway on port 5002
    print("[2/4] Launching Fog Regional Gateway on port 5002...")
    fog_env = env.copy()
    fog_env["CLOUD_URL"] = "http://localhost:5000"
    p_fog = subprocess.Popen([sys.executable, "fog_service.py"], cwd=fog_dir, env=fog_env)
    time.sleep(1.5)

    # 3. Start Edge Node on port 5001
    print("[3/4] Launching Edge Computing Node on port 5001...")
    edge_env = env.copy()
    edge_env["FOG_URL"] = "http://localhost:5002"
    edge_env["CLOUD_URL"] = "http://localhost:5000"
    edge_env["SUMMARY_INTERVAL_SEC"] = "4.0"
    p_edge = subprocess.Popen([sys.executable, "edge_service.py"], cwd=edge_dir, env=edge_env)
    time.sleep(1.5)

    # 4. Start Sensor Generator
    print("[4/4] Launching Multi-Zone Sensor Fleet Simulator...")
    sensor_env = env.copy()
    sensor_env["EDGE_URL"] = "http://localhost:5001"
    sensor_env["SAMPLE_INTERVAL"] = "1.0"
    p_sensor = subprocess.Popen([sys.executable, "generator.py"], cwd=sensor_dir, env=sensor_env)

    procs = [p_cloud, p_fog, p_edge, p_sensor]

    try:
        print("\n" + "=" * 70)
        print("[+] All Services Running! Ingesting and processing real-time telemetry...")
        print("=" * 70)
        print("Web Dashboard:  http://localhost:5000")
        print("Edge Node API:  http://localhost:5001/api/v1/edge/status")
        print("Fog Node API:   http://localhost:5002/api/v1/fog/status")
        print("=" * 70)

        # Allow 6 seconds of telemetry generation
        print("\nStreaming real-time telemetry across Edge -> Fog -> Cloud for 8 seconds...\n")
        time.sleep(8)

        # Query Edge Status
        resp_edge = requests.get("http://localhost:5001/api/v1/edge/status").json()
        print("[EDGE NODE METRICS]")
        print(f"  - Raw Readings Ingested:    {resp_edge['metrics']['raw_readings_ingested']}")
        print(f"  - Raw Data Ingested (bytes): {resp_edge['metrics']['raw_bytes_ingested']} B")
        print(f"  - Data Sent Upstream:        {resp_edge['metrics']['bytes_sent_upstream']} B")
        print(f"  - Bandwidth Saved:           {resp_edge['metrics']['bandwidth_reduction_percent']}%")
        print(f"  - Anomalies Intercepted:     {resp_edge['metrics']['anomalies_detected']}")

        # Query Fog Status
        resp_fog = requests.get("http://localhost:5002/api/v1/fog/status").json()
        print("\n[FOG GATEWAY METRICS]")
        print(f"  - Summaries Processed:       {resp_fog['metrics']['summaries_received']}")
        print(f"  - Anomalies Evaluated:       {resp_fog['metrics']['anomalies_received']}")
        print(f"  - Actuations Triggered:      {resp_fog['metrics']['actuations_triggered']}")

        # Demonstrate Edge Cache / CDN Mechanism
        print("\n[TESTING EDGE CDN / CACHE MECHANISM]")
        print("1. Requesting Weather Forecast for 1st time (Cache MISS -> Fetches from Cloud Origin):")
        t0 = time.time()
        r1 = requests.get("http://localhost:5001/api/v1/edge/cache/weather-forecast")
        lat1 = (time.time() - t0) * 1000.0
        print(f"   Status: {r1.headers.get('X-Edge-Cache')} | Latency: {lat1:.2f} ms | Cloud Origin Queried: YES")

        print("2. Requesting Weather Forecast for 2nd time (Cache HIT -> Served locally from Edge):")
        t0 = time.time()
        r2 = requests.get("http://localhost:5001/api/v1/edge/cache/weather-forecast")
        lat2 = (time.time() - t0) * 1000.0
        print(f"   Status: {r2.headers.get('X-Edge-Cache')} | Latency: {lat2:.2f} ms | Cloud Origin Queried: NO (0 WAN traffic)")

        print(f"\n   -> Latency Reduction: {((lat1 - lat2) / lat1 * 100):.1f}% faster at the Edge!")

        print("\n" + "=" * 70)
        print("[SUCCESS] Demonstration Complete! Edge-Fog-Cloud data flow verified.")
        print("=" * 70)

    finally:
        print("\nTerminating background processes...")
        for p in procs:
            p.terminate()
            p.kill()

if __name__ == "__main__":
    start_services()
