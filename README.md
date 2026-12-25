# Smart Agriculture: Edge–Fog–Cloud Architecture

A complete, production-grade implementation of a hierarchical **Edge–Fog–Cloud IoT architecture** for large-scale **Smart Agriculture**, containerized with **Docker**, simulated with **Mininet/SDN**, and equipped with real-time local anomaly detection, automated regional actuation, and an Edge CDN cache.

---

## System Architecture

```
+-----------------------------------------------------------------------------------------+
|                                      CLOUD LAYER                                        |
|                          (Global Analytics, Big Data, Master CDN)                      |
|                                    [ Port :5000 ]                                       |
+--------------------------------------------▲--------------------------------------------+
                                             │ Aggregated Telemetry & Long-Term Trends
                                             │ (WAN / Backhaul Link: High Latency, Metered)
+--------------------------------------------▼--------------------------------------------+
|                                       FOG LAYER                                         |
|                  (Field Gateway, Multi-Zone Aggregation, Local Actuation)                |
|                                    [ Port :5002 ]                                       |
|  * Autonomous Control: Irrigation Valves, Crop Misters, Anti-Frost Heaters              |
+--------------------------------------------▲--------------------------------------------+
                                             │ Filtered Summaries & Anomaly Alerts Only
                                             │ (Field Substation LAN: ~10ms Latency)
+--------------------------------------------▼--------------------------------------------+
|                                      EDGE LAYER                                         |
|                (Real-time Ingestion, Anomaly Detection, Edge CDN Cache)                 |
|                                    [ Port :5001 ]                                       |
|  * Anomaly Interception: Severe Drought, Frost Risk, Heat Stress                        |
|  * Edge CDN Cache: Weather Forecasts & Agronomic Crop Reports (<1ms response)            |
|  * Bandwidth Reduction: Filters ~85%–95% of nominal raw data                            |
+--------------------------------------------▲--------------------------------------------+
                                             │ High-Frequency Raw Streaming (~1.5s)
+--------------------------------------------┴--------------------------------------------+
|                                    IOT SENSOR FLEET                                     |
|               (Zone-A Greenhouse, Zone-B Orchard, Zone-C Wheat, Zone-D Vineyard)         |
|               Soil Moisture (%), Soil Temp (°C), Air Temp (°C), Humidity (%)             |
+-----------------------------------------------------------------------------------------+
```

---

## Key Features & Requirement Fulfillment

| # | Requirement | Implementation Component | Technical Mechanism |
|---|---|---|---|
| **1** | **Simulated Sensor Data** | `sensor_generator/` | Simulates multi-zone soil moisture, soil temperature, ambient temperature, air humidity, and battery levels with realistic environmental drift and anomaly injection. |
| **2** | **Edge Docker Container** | `edge/` (`edge-node`) | Containerized edge service running on port `5001` ingesting streaming telemetry at high frequency. |
| **3** | **Abnormal Condition Detection** | `edge/anomaly_detector.py` | Detects `SOIL_DROUGHT_CRITICAL` (<20%), `SOIL_WATERLOGGING` (>85%), `FROST_WARNING` (<5°C), and `HEAT_STRESS` (>38°C) in real-time. |
| **4** | **Relevant/Processed Data to Fog** | `edge/edge_service.py` | Immediately pushes critical alerts and condenses normal readings into periodic statistical summaries (reducing upstream bandwidth by >85%). |
| **5** | **Aggregated Info to Cloud** | `fog/fog_service.py` | Aggregates multi-zone health index, triggers local hardware actuations (valves/pumps), and syncs consolidated summaries to `cloud-server:5000`. |
| **6** | **Mininet / SDN Representation** | `mininet/smart_agri_sdn_topo.py` | Emulates the multi-tier OpenFlow SDN topology with propagation delays, link bandwidth limits (100Mbps Edge $\to$ 20Mbps Fog $\to$ 5Mbps WAN), and QoS flow prioritization (`mininet/sdn_controller.py`). |
| **7** | **Edge Cache / CDN Mechanism** | `edge/edge_cache.py` | In-memory Edge CDN cache with TTL for high-frequency queries (`/api/v1/edge/cache/crop-report`, `/api/v1/edge/cache/weather-forecast`), returning cache hits in <1ms with 0 WAN traffic. |
| **8** | **Data Flow & Edge Benefits** | Web UI & Live Dashboard | Real-time animated dashboard on `http://localhost:5000` demonstrating bandwidth savings, edge cache hit ratio, and ultra-low latency response. |

---

## Why Edge Processing is Beneficial for Smart Agriculture

1. **Massive Bandwidth & Cost Savings**:
   - In a large farm with hundreds of sensors emitting readings every second, sending raw packets over cellular/satellite 4G/5G links is cost-prohibitive.
   - The Edge layer filters and aggregates nominal telemetry, reducing upstream WAN transmissions by **85% to 95%**.
2. **Ultra-Low Latency Actuation**:
   - Severe conditions like sudden frost or irrigation pump failure require instant intervention within milliseconds.
   - Processing locally at the Edge and Fog triggers pumps and heating canopies in **< 5ms**, eliminating the ~100ms round-trip delay to the cloud.
3. **Offline Resilience / Fault Tolerance**:
   - Rural farm areas often experience intermittent WAN connectivity.
   - Edge and Fog nodes continue autonomous operation, monitoring, and safety actuations even when the Cloud is disconnected.
4. **Local CDN Acceleration**:
   - Field workers and automated tractors frequently access weather reports and crop guidelines. Caching them at the Edge delivers sub-millisecond response times with zero cloud egress cost.

---

## How to Run

### Option 1: Quickstart with Docker Compose (Recommended)

1. Make sure Docker is running on your system.
2. Run the deployment script:
   - **Windows**: Double-click `run_demo.bat` or run `.\run_demo.bat`
   - **Linux / macOS**: Run `chmod +x run_demo.sh && ./run_demo.sh`
   - Or run standard docker command:
     ```bash
     docker compose up --build -d
     ```
3. Open your browser and navigate to:
   - **Cloud Web Dashboard & Architecture Monitor**: `http://localhost:5000`
   - **Edge Node Status & Cache Endpoint**: `http://localhost:5001/api/v1/edge/status`
   - **Fog Gateway Regional Status**: `http://localhost:5002/api/v1/fog/status`

---

### Option 2: Running the Mininet SDN Simulation

To evaluate the network under realistic propagation delays and SDN OpenFlow traffic control:

```bash
# 1. Start SDN Controller (Optional)
ryu-manager mininet/sdn_controller.py

# 2. Launch Mininet Topology
sudo python3 mininet/smart_agri_sdn_topo.py
```

Inside the Mininet CLI:
```bash
mininet> pingall
mininet> h_sensors ping -c 3 h_edge    # ~2ms latency (Local LAN)
mininet> h_fog ping -c 3 h_cloud       # ~130ms latency (WAN Link)
```

---

## REST API Reference

### Edge Node (`http://localhost:5001`)
- `POST /api/v1/sensors/reading`: Ingests high-frequency raw telemetry from probes.
- `GET /api/v1/edge/cache/weather-forecast`: Edge CDN cached weather report (`X-Edge-Cache: HIT/MISS`).
- `GET /api/v1/edge/cache/crop-report?crop=wheat|vineyard`: Edge CDN cached agronomic advisory.
- `GET /api/v1/edge/status`: Ingested metrics, bandwidth saved, and detected anomalies.

### Fog Gateway (`http://localhost:5002`)
- `POST /api/v1/fog/anomaly`: Ingests critical alert and executes immediate actuator rules.
- `POST /api/v1/fog/summary`: Ingests periodic compressed edge summaries.
- `GET /api/v1/fog/status`: Multi-zone health scores and recent valve/pump actuations.

### Cloud Server (`http://localhost:5000`)
- `GET /`: Interactive web dashboard and visual architecture pipeline.
- `POST /api/v1/cloud/telemetry`: Ingests aggregated regional telemetry batches.
- `GET /api/v1/cloud/overview`: Panoramic end-to-end system telemetry.
- `GET /api/v1/cloud/crop-report`: Origin master crop repository.
- `GET /api/v1/cloud/weather-forecast`: Origin master weather forecast.
