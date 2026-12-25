# Smart Agriculture: Edge–Fog–Cloud Tutorial & Documentation

**Student Name:** David Shanly  
**Roll Number:** 23i211  

---

# Abstract

This project demonstrates a Smart Agriculture system using an Edge–Fog–Cloud architecture. In a typical farm, many IoT sensors continuously collect information such as soil moisture, temperature, humidity, and battery level. Sending all this data directly to the cloud can increase network usage and delay the response to important events.

To solve this problem, the project processes sensor data at the Edge, closer to where the sensors are located. The Edge node checks the readings in real time and identifies conditions such as drought, waterlogging, frost, and heat stress. Normal readings are grouped into 5-second summaries before being sent to the Fog layer, which helps reduce unnecessary network traffic.

The Fog gateway collects information from different farm zones and can respond to detected problems by triggering actuators such as irrigation pumps, soil heaters, and canopy misters. The Cloud layer is used for storing historical data and displaying the overall system through a web dashboard.

The project also includes SDN-based network simulation using Mininet and Ryu, along with an Edge cache for frequently requested weather and crop information. Overall, the system shows how Edge and Fog computing can reduce network traffic, provide faster responses, and allow the farm to continue basic operations even when cloud connectivity is unavailable.

---

# 1. Introduction

Smart farms use IoT sensors to continuously monitor conditions such as soil moisture, temperature, and humidity. If every sensor reading is sent directly to the cloud, it can create unnecessary network traffic and increase response time.

This project implements an Edge–Fog–Cloud architecture to handle the data closer to where it is generated.

* **Edge Node:** Receives sensor data, checks for abnormal conditions, and creates periodic summaries.
* **Fog Gateway:** Collects data from different zones and controls the required field actuators.
* **Cloud Server:** Stores data and provides the main monitoring dashboard.
* **SDN (Mininet):** Simulates network conditions and gives priority to important agricultural alerts.
* **Edge CDN Cache:** Stores frequently requested weather and crop information locally to reduce repeated cloud requests.

---

# 2. Architecture (Sensor → Edge → Fog → Cloud)

The system is divided into four main Docker-based services. Sensor data moves through the different layers as follows:

1. **IoT Sensor Generator:** Simulates 12 sensors across four farm zones: Greenhouse, Orchard, Wheat Field, and Vineyard. The sensors generate soil moisture, soil temperature, air temperature, humidity, and battery readings every 1.5 seconds.
2. **Edge Computing Node:** Runs on port 5001. It receives the sensor data and checks for abnormal conditions such as drought, frost, and heat stress. Normal readings are grouped into 5-second summaries before being sent to the Fog layer. The Edge node also provides local caching.
3. **Fog Gateway:** Runs on port 5002. It receives the Edge summaries and anomaly alerts. Based on the detected condition, it can trigger irrigation pumps, soil heaters, or canopy misters.
4. **Cloud Server:** Runs on port 5000. It receives the aggregated data from the Fog layer, stores the information, and provides the main web dashboard.

![Figure 1: Smart Agriculture Edge–Fog–Cloud Architecture](figures/fig1_architecture.png)

***Figure 1: Smart Agriculture Edge–Fog–Cloud Architecture***

---

# 3. Requirements

The project can be run using the following setup:

* **Operating System:** Windows, Linux, or macOS
* **Python:** Version 3.10 or higher
* **Python Libraries:** Flask, requests, python-docx
* **Docker:** Docker Desktop (for containerized deployment)
* **SDN Simulation:** Mininet and Ryu (optional, using Linux or WSL2)

**Installing the required Python packages:**

```bash
pip install flask requests python-docx
```

---

# 4. Implementation Steps

## Step 1: Generate Simulated Sensor Data

The sensor generator simulates 12 sensors across four farm zones. Each sensor produces a new reading every 1.5 seconds.

**Simulated Sensor Reading Generator**

```python
def generate_reading(sensor_id, zone_id):
    return {
        "sensor_id": sensor_id,
        "zone_id": zone_id,
        "timestamp": time.time(),
        "soil_moisture": round(random.uniform(25.0, 60.0), 2),
        "soil_temperature": round(random.uniform(18.0, 26.0), 2),
        "air_temperature": round(random.uniform(20.0, 28.0), 2),
        "air_humidity": round(random.uniform(45.0, 70.0), 2),
        "battery_level": 98.0
    }
```

---

## Step 2: Run the Edge Docker Container

The Edge service is packaged as a Docker container and runs on port 5001.

**Edge Dockerfile**

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5001
CMD ["python", "edge_service.py"]
```

---

## Step 3: Detect Abnormal Conditions at the Edge

The Edge node checks each sensor reading against predefined safety limits. If an abnormal condition is detected, an alert is generated immediately.

The system checks for:

* Soil drought
* Soil waterlogging
* Frost
* Heat stress

**Edge Anomaly Detection**

```python
def detect_anomaly(reading: dict) -> dict | None:
    moist = reading.get("soil_moisture", 0)
    soil_temp = reading.get("soil_temperature", 0)
    air_temp = reading.get("air_temperature", 0)

    if moist < 20.0:
        return {"type": "SOIL_DROUGHT_CRITICAL",
                "severity": "CRITICAL", "value": moist}

    if moist > 85.0:
        return {"type": "SOIL_WATERLOGGING",
                "severity": "HIGH", "value": moist}

    if soil_temp < 5.0 or air_temp < 2.0:
        return {"type": "FROST_WARNING",
                "severity": "CRITICAL",
                "value": min(soil_temp, air_temp)}

    if soil_temp > 38.0 or air_temp > 42.0:
        return {"type": "HEAT_STRESS_WARNING",
                "severity": "HIGH",
                "value": max(soil_temp, air_temp)}

    return None
```

---

## Step 4: Send Processed Data to the Fog

Instead of sending every normal reading to the Fog layer, the Edge node stores the readings temporarily and creates one summary every 5 seconds.

This reduces the amount of data that needs to travel through the network while still providing useful information about each zone.

**Edge Summarization**

```python
def summary_worker():
    while True:
        time.sleep(5.0)

        with buffer_lock:
            for zone_id, readings in list(zone_buffers.items()):
                if readings:
                    summary = {
                        "zone_id": zone_id,
                        "reading_count": len(readings),
                        "soil_moisture_avg":
                            round(sum(r["soil_moisture"] for r in readings)
                            / len(readings), 2),
                        "soil_temperature_avg":
                            round(sum(r["soil_temperature"] for r in readings)
                            / len(readings), 2)
                    }

                    requests.post(
                        f"{FOG_URL}/api/v1/fog/summary",
                        json=summary
                    )

                    zone_buffers[zone_id] = []
```

---

## Step 5: Process Data at the Fog and Trigger Actuators

The Fog gateway receives summaries and anomaly alerts from the Edge node. It decides which actuator should be activated based on the detected condition.

For example:

* **Drought:** Start irrigation pump
* **Frost:** Start soil heaters
* **Heat stress:** Activate canopy misters
* **Waterlogging:** Stop irrigation pump

**Fog Actuation Logic**

```python
def evaluate_actuation_rules(zone_id, anomaly):
    anom_type = anomaly.get("type")

    if anom_type == "SOIL_DROUGHT_CRITICAL":
        trigger_actuator(
            zone_id,
            "VALVE_OPEN_IRRIGATION_PUMP_HIGH",
            "Soil drought. Starting pump."
        )

    elif anom_type == "FROST_WARNING":
        trigger_actuator(
            zone_id,
            "START_UNDERGROUND_SOIL_HEATERS",
            "Frost hazard. Engaging heaters."
        )

    elif anom_type == "HEAT_STRESS_WARNING":
        trigger_actuator(
            zone_id,
            "ACTIVATE_CANOPY_MISTING_SYSTEM",
            "Heat stress. Starting misters."
        )

    elif anom_type == "SOIL_WATERLOGGING":
        trigger_actuator(
            zone_id,
            "VALVE_CLOSE_IRRIGATION_PUMP",
            "Soil saturated. Closing pump."
        )
```

---

## Step 6: Send Aggregated Data to the Cloud

The Fog gateway periodically sends the processed data to the Cloud server. The Cloud stores the information and updates the monitoring dashboard.

**Cloud Telemetry Endpoint**

```python
@app.route("/api/v1/cloud/telemetry", methods=["POST"])
def receive_fog_telemetry():
    data = request.get_json()
    telemetry_history.append(data)

    return jsonify({
        "status": "SUCCESS",
        "message": "Telemetry stored"
    }), 200
```

---

## Step 7: Simulate the Network Using Mininet and SDN

Mininet is used to simulate the communication network between the different layers. The topology represents different network conditions between Sensor, Edge, Fog, and Cloud.

The simulated links include bandwidth limits, delays, and packet loss.

```python
# Sensor -> Edge
self.addLink(h_sensors, s_edge,
             cls=TCLink, bw=100, delay='1ms')

# Edge -> Fog
self.addLink(s_edge, s_fog,
             cls=TCLink, bw=20, delay='10ms')

# Fog -> Cloud
self.addLink(s_fog, s_cloud,
             cls=TCLink, bw=5, delay='60ms', loss=1)
```

---

## Step 8: Implement the Edge Cache

The Edge node also includes an in-memory cache for frequently requested weather and crop information.

When the requested information is already available in the cache, it is returned locally. Otherwise, the Edge node requests it from the Cloud and stores the response for future requests.

The cache uses a **300-second TTL**.

```python
def get_or_fetch(self, key, origin_endpoint):
    now = time.time()
    # Cache HIT: Served from local Edge RAM in < 1ms
    if key in self.cache_store and now < self.cache_store[key]["expires_at"]:
        return self.cache_store[key]["data"], "HIT", 0.8
    
    # Cache MISS: Fetch from Cloud origin over WAN
    resp = requests.get(f"{self.cloud_origin}{origin_endpoint}")
    data = resp.json()
    self.cache_store[key] = {"data": data, "expires_at": now + 300}
    return data, "MISS", 65.0
```

---

# 5. How to Run the Project from Docker Hub

The complete system is available as Docker images on Docker Hub under the username **davidshanlyv**. This allows the project to be run without installing the Python dependencies manually.

## Step 1: Docker Hub Images

The project contains four Docker images:

* **Cloud Server & Dashboard:** `davidshanlyv/agri-cloud:latest` — Port `5000`
* **Fog Gateway:** `davidshanlyv/agri-fog:latest` — Port `5002`
* **Edge Processing Node:** `davidshanlyv/agri-edge:latest` — Port `5001`
* **IoT Sensor Generator:** `davidshanlyv/agri-sensor:latest`

## Step 2: Pull and Start the Containers

Run:

```bash
docker compose -f docker-compose.hub.yml up -d
```

On Windows, the containers can also be started using:

```text
run_from_dockerhub.bat
```

## Step 3: Open the Web Interfaces

Once the containers are running, open a web browser and use:

* **Cloud Dashboard:** `http://localhost:5000`
* **Edge Console:** `http://localhost:5001`
* **Fog Gateway:** `http://localhost:5002`

The Cloud dashboard shows the overall system status, sensor data, alerts, and actuator events.

The Edge console shows incoming sensor readings and local anomaly detection.

The Fog console shows actuator actions and data received from the Edge layer.

## Step 4: Test the Edge Cache

Open the Cloud Dashboard and find the **Edge CDN / Cache Interactive Tester**.

1. Click **Fetch Weather Forecast** for the first time. A **CACHE MISS** should be shown because the data is fetched from the Cloud.
2. Click it again. A **CACHE HIT** should be shown because the data is now available in the Edge cache.

## Step 5: Stop the Containers

After completing the test, stop the containers using:

```bash
docker compose -f docker-compose.hub.yml down
```

---

# 6. Output and System Screenshots

## 6.1 Cloud Web Dashboard

The Cloud dashboard provides an overall view of the Smart Agriculture system. It displays the system KPIs, sensor data from the different zones, anomaly alerts, and actuator activity.

![Screenshot 1: Cloud Web Dashboard showing system status and actuator information](figures/screenshot_dashboard_light.png)

***Screenshot 1: Cloud Web Dashboard showing system status and actuator information***

## 6.2 Edge Computing Node

The Edge console displays the sensor readings received from the 12 simulated probes. It also shows the locally detected anomalies and the processed data being sent to the Fog layer.

![Screenshot 2: Edge Computing Node showing sensor telemetry and anomaly detection](figures/screenshot_edge_node_light.png)

***Screenshot 2: Edge Computing Node showing sensor telemetry and anomaly detection***

## 6.3 Fog Gateway

The Fog console displays the summaries received from the Edge node and the actuator actions triggered for different farm conditions.

![Screenshot 3: Fog Gateway showing actuator events and Cloud synchronization](figures/screenshot_fog_gateway_light.png)

***Screenshot 3: Fog Gateway showing actuator events and Cloud synchronization***

## 6.4 Edge CDN Cache Test

The CDN test demonstrates the difference between accessing data from the Cloud and accessing the same data from the local Edge cache.

![Screenshot 4(a): CDN Cache MISS](figures/screenshot_cache_miss.png)

***Screenshot 4(a): CDN Cache MISS***

![Screenshot 4(b): CDN Cache HIT](figures/screenshot_cache_hit.png)

***Screenshot 4(b): CDN Cache HIT***

---

# 7. Conclusion

The Smart Agriculture project demonstrates how Edge, Fog, and Cloud computing can work together to improve the handling of IoT data in a farm environment.

The main benefits demonstrated by the project are:

1. **Reduced Network Traffic:** Normal sensor readings are processed and summarized at the Edge instead of sending every reading to the Cloud.
2. **Faster Response:** Important conditions such as drought, frost, heat stress, and waterlogging are detected locally at the Edge.
3. **Local Actuation:** The Fog gateway can respond to alerts by controlling irrigation pumps, heaters, and misters without waiting for the Cloud.
4. **Better Availability:** Local Edge and Fog processing allows important monitoring and control functions to continue even when Cloud connectivity is temporarily unavailable.
5. **Faster Data Access:** Frequently requested weather and crop information can be served directly from the Edge cache instead of repeatedly requesting it from the Cloud.
