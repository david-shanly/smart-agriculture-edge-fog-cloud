# Mininet / SDN Network Emulation for Smart Agriculture

This directory contains the Software-Defined Networking (SDN) topology and controller to emulate and evaluate the communication layer between the IoT Sensors, Edge Node, Fog Node, and Cloud Data Center.

## Network Topology Overview
```
[ h_sensors ] --(100Mbps, 1ms)--> [ s1 (Edge Switch) ] <--(100Mbps, 1ms)--> [ h_edge ]
                                         |
                              (20Mbps, 10ms delay) [Field LAN]
                                         |
                                  [ s2 (Fog Switch) ]  <--(100Mbps, 2ms)--> [ h_fog ]
                                         |
                              (5Mbps, 60ms delay, 1% loss) [WAN/Cellular Backhaul]
                                         |
                                  [ s3 (Cloud Switch)] <--(1Gbps, 1ms)--> [ h_cloud ]
                                         |
                                [ SDN Controller (c0) ]
```

## How to Run the Mininet SDN Emulation
*(Run in a Linux environment or WSL2/Ubuntu VM with Mininet and Open vSwitch installed)*

### 1. Install Mininet and Ryu (if not already installed)
```bash
sudo apt-get update
sudo apt-get install -y mininet openvswitch-switch python3-pip
pip install ryu
```

### 2. Launch the SDN Controller (Optional)
```bash
ryu-manager mininet/sdn_controller.py
```

### 3. Start the Mininet Topology
```bash
sudo python3 mininet/smart_agri_sdn_topo.py
```

### 4. Running Benchmarks in the Mininet CLI
- **Test Sensor-to-Edge latency**:
  ```bash
  mininet> h_sensors ping -c 3 h_edge
  # Expected round-trip time: ~2ms
  ```
- **Test Sensor-to-Cloud WAN backhaul latency**:
  ```bash
  mininet> h_sensors ping -c 3 h_cloud
  # Expected round-trip time: ~140ms with jitter/loss
  ```
- **Observe Why Edge Processing is Beneficial**:
  - Without Edge: 100% of high-frequency sensor readings must traverse the high-latency (60ms), 5Mbps constrained link, causing queue saturation and packet drops.
  - With Edge: Over 90% of raw data is filtered and compressed locally; only condensed summaries and urgent anomalies traverse the WAN.
