"""
Automated Verification & Validation Test Suite for Smart Agriculture
Edge-Fog-Cloud Hierarchical Architecture
====================================================================
"""

import sys
import os
import time
import subprocess
import requests
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def run_verification():
    print("=" * 75)
    print("  SMART AGRICULTURE: EDGE-FOG-CLOUD AUTOMATED VERIFICATION SUITE")
    print("=" * 75)

    env = os.environ.copy()
    env["PYTHONPATH"] = BASE_DIR

    # Start Cloud Server
    print("\n[+] Starting Cloud Analytics Server (Port 5000)...")
    cloud_env = env.copy()
    cloud_env["EDGE_URL"] = "http://127.0.0.1:5001"
    cloud_env["FOG_URL"] = "http://127.0.0.1:5002"
    p_cloud = subprocess.Popen([sys.executable, "cloud_service.py"], cwd=os.path.join(BASE_DIR, "cloud"), env=cloud_env)
    time.sleep(1.5)

    # Start Fog Gateway
    print("[+] Starting Fog Regional Gateway (Port 5002)...")
    fog_env = env.copy()
    fog_env["CLOUD_URL"] = "http://127.0.0.1:5000"
    p_fog = subprocess.Popen([sys.executable, "fog_service.py"], cwd=os.path.join(BASE_DIR, "fog"), env=fog_env)
    time.sleep(1.5)

    # Start Edge Node
    print("[+] Starting Edge Computing Node (Port 5001)...")
    edge_env = env.copy()
    edge_env["FOG_URL"] = "http://127.0.0.1:5002"
    edge_env["CLOUD_URL"] = "http://127.0.0.1:5000"
    edge_env["SUMMARY_INTERVAL_SEC"] = "5.0"
    p_edge = subprocess.Popen([sys.executable, "edge_service.py"], cwd=os.path.join(BASE_DIR, "edge"), env=edge_env)
    time.sleep(1.5)

    procs = [p_cloud, p_fog, p_edge]
    test_results = []

    try:
        # TEST 1: Health & Connectivity of All Nodes
        print("\n" + "-" * 75)
        print("TEST 1: Verifying Health Check & Connectivity across all 3 tiers")
        print("-" * 75)
        r_cloud = requests.get("http://127.0.0.1:5000/")
        r_fog = requests.get("http://127.0.0.1:5002/api/v1/fog/status")
        r_edge = requests.get("http://127.0.0.1:5001/api/v1/edge/status")
        
        t1_pass = (r_cloud.status_code == 200 and r_fog.status_code == 200 and r_edge.status_code == 200)
        test_results.append(("Tier Connectivity & Health (Cloud, Fog, Edge)", t1_pass))
        print(f"  -> Cloud Web UI:  HTTP {r_cloud.status_code}")
        print(f"  -> Fog Gateway:   HTTP {r_fog.status_code}")
        print(f"  -> Edge Node:     HTTP {r_edge.status_code}")
        print(f"  [RESULT]: {'PASS' if t1_pass else 'FAIL'}")

        # TEST 2: High-Frequency Nominal Sensor Streaming & Bandwidth Reduction
        print("\n" + "-" * 75)
        print("TEST 2: Ingesting Nominal Sensor Stream & Measuring Bandwidth Reduction")
        print("-" * 75)
        for i in range(40):
            reading = {
                "sensor_id": f"SN-WHEAT-{i%5:02d}",
                "zone_id": "Zone-C-WheatField",
                "timestamp": time.time(),
                "soil_moisture": 32.5,
                "soil_temperature": 22.0,
                "air_temperature": 24.0,
                "air_humidity": 55.0,
                "battery_level": 98.0
            }
            requests.post("http://127.0.0.1:5001/api/v1/sensors/reading", json=reading)
        
        # Allow edge worker to summarize
        time.sleep(5.5)
        status_edge = requests.get("http://127.0.0.1:5001/api/v1/edge/status").json()
        m = status_edge["metrics"]
        raw_ingested = m["raw_readings_ingested"]
        bandwidth_saved_pct = m["bandwidth_reduction_percent"]
        t2_pass = raw_ingested >= 40 and bandwidth_saved_pct > 70.0
        test_results.append(("Nominal Data Filtering & Edge Bandwidth Reduction", t2_pass))
        print(f"  -> Raw Readings Ingested at Edge: {raw_ingested}")
        print(f"  -> Raw Bytes Ingested:            {m['raw_bytes_ingested']} Bytes")
        print(f"  -> Bytes Transmitted Upstream:    {m['bytes_sent_upstream']} Bytes")
        print(f"  -> Bandwidth Reduction Achieved:  {bandwidth_saved_pct}%")
        print(f"  [RESULT]: {'PASS' if t2_pass else 'FAIL'}")

        # TEST 3: Edge Anomaly Detection & Autonomous Fog Actuation
        print("\n" + "-" * 75)
        print("TEST 3: Injecting Anomalies -> Real-time Edge Interception -> Fog Actuation")
        print("-" * 75)
        
        # Inject Drought Anomaly (< 20% soil moisture)
        drought_reading = {
            "sensor_id": "SN-ORCHARD-01",
            "zone_id": "Zone-B-Orchard",
            "timestamp": time.time(),
            "soil_moisture": 12.4, # Critical Drought
            "soil_temperature": 34.0,
            "air_temperature": 36.0,
            "air_humidity": 20.0,
            "battery_level": 95.0
        }
        resp_anom = requests.post("http://127.0.0.1:5001/api/v1/sensors/reading", json=drought_reading).json()
        time.sleep(1.0)

        # Check Fog Actuation
        status_fog = requests.get("http://127.0.0.1:5002/api/v1/fog/status").json()
        actuations = status_fog.get("recent_actuations", [])
        act_triggered = any("VALVE_OPEN_IRRIGATION" in a.get("action", "") for a in actuations)
        
        t3_pass = (resp_anom.get("status") == "ANOMALY_DETECTED") and act_triggered
        test_results.append(("Edge Anomaly Detection & Automated Fog Pump Actuation", t3_pass))
        print(f"  -> Edge Anomaly Status:  {resp_anom.get('status')}")
        print(f"  -> Detected Alert Type:   {resp_anom.get('alert', {}).get('anomaly_type')}")
        print(f"  -> Fog Actuator Response: {actuations[-1]['action'] if actuations else 'None'}")
        print(f"  -> Actuation Reason:      {actuations[-1]['reason'] if actuations else 'None'}")
        print(f"  [RESULT]: {'PASS' if t3_pass else 'FAIL'}")

        # TEST 4: Fog-to-Cloud Telemetry Synchronization
        print("\n" + "-" * 75)
        print("TEST 4: Fog-to-Cloud Periodic Telemetry Synchronization")
        print("-" * 75)
        overview = requests.get("http://127.0.0.1:5000/api/v1/cloud/overview").json()
        edge_connected = "error" not in overview.get("edge", {})
        fog_connected = "error" not in overview.get("fog", {})
        t4_pass = edge_connected and fog_connected
        test_results.append(("Fog-to-Cloud Hierarchical Telemetry Sync", t4_pass))
        print(f"  -> Cloud View of Edge: Connected ({overview['edge'].get('node', 'Edge-01')})")
        print(f"  -> Cloud View of Fog:  Connected ({overview['fog'].get('node', 'Fog-01')})")
        print(f"  [RESULT]: {'PASS' if t4_pass else 'FAIL'}")

        # TEST 5: Edge CDN Caching (HIT vs MISS & Latency Benchmark)
        print("\n" + "-" * 75)
        print("TEST 5: Edge CDN / Cache Mechanism (HIT vs MISS & Latency)")
        print("-" * 75)
        
        # 1st Request: Cache MISS (Fetches from Cloud Origin)
        t_start1 = time.time()
        res1 = requests.get("http://127.0.0.1:5001/api/v1/edge/cache/crop-report?crop=wheat")
        lat1 = (time.time() - t_start1) * 1000.0
        h1 = res1.headers.get("X-Edge-Cache")

        # 2nd Request: Cache HIT (Served locally from Edge memory)
        t_start2 = time.time()
        res2 = requests.get("http://127.0.0.1:5001/api/v1/edge/cache/crop-report?crop=wheat")
        lat2 = (time.time() - t_start2) * 1000.0
        h2 = res2.headers.get("X-Edge-Cache")

        t5_pass = (h1 == "MISS" and h2 == "HIT" and res1.status_code == 200 and res2.status_code == 200)
        test_results.append(("Edge CDN Cache (MISS -> Fetch -> HIT with 0 WAN)", t5_pass))
        print(f"  -> Request 1 (Initial):      Status: {h1} | Latency: {lat1:.2f} ms | Source: Cloud Origin")
        print(f"  -> Request 2 (Subsequent):   Status: {h2} | Latency: {lat2:.2f} ms | Source: Local Edge Cache")
        print(f"  -> Local Cache Speedup:      {((lat1 - lat2) / lat1 * 100):.1f}% faster")
        print(f"  [RESULT]: {'PASS' if t5_pass else 'FAIL'}")

        # FINAL SUMMARY TABLE
        print("\n" + "=" * 75)
        print("                       VERIFICATION SUMMARY REPORT                      ")
        print("=" * 75)
        all_passed = True
        for name, passed in test_results:
            status_str = "[PASS]" if passed else "[FAIL]"
            if not passed: all_passed = False
            print(f"  {status_str} - {name}")
        print("=" * 75)
        if all_passed:
            print("  ALL 5 ARCHITECTURAL VERIFICATION SUITES PASSED SUCCESSFULLY! ")
        else:
            print("  SOME TESTS FAILED - CHECK LOGS ABOVE.")
        print("=" * 75)

    finally:
        print("\n[+] Shutting down test server instances...")
        for p in procs:
            p.terminate()
            p.kill()

if __name__ == "__main__":
    run_verification()
