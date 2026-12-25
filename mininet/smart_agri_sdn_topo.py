#!/usr/bin/env python3
"""
Smart Agriculture Mininet SDN Network Topology & Data Flow Emulation
=====================================================================
Demonstrates the Edge-Fog-Cloud hierarchical network with OpenFlow SDN switches,
realistic bandwidth constraints, propagation delays, and packet loss profiles.

Topology Layout:
[ h_sensors ] --(100Mbps, 1ms)--> [ s_edge ] <--(100Mbps, 1ms)--> [ h_edge ]
                                      |
                           (20Mbps, 10ms delay) [Field LAN]
                                      |
                                  [ s_fog ]  <--(100Mbps, 2ms)--> [ h_fog ]
                                      |
                           (5Mbps, 60ms delay, 1% loss) [Agri-WAN Backhaul]
                                      |
                                  [ s_cloud ] <--(1Gbps, 1ms)--> [ h_cloud ]
                                      |
                             [ SDN Controller (c0) ]
"""

import sys
import time
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.link import TCLink
from mininet.cli import CLI
from mininet.log import setLogLevel, info

class SmartAgriSDNTopo(Topo):
    def build(self):
        info("*** Creating OpenFlow SDN Switches for Edge, Fog, Cloud\n")
        s_edge = self.addSwitch('s1', dpid='0000000000000001', cls=OVSSwitch)
        s_fog = self.addSwitch('s2', dpid='0000000000000002', cls=OVSSwitch)
        s_cloud = self.addSwitch('s3', dpid='0000000000000003', cls=OVSSwitch)

        info("*** Creating End-System Network Hosts\n")
        h_sensors = self.addHost('h_sensors', ip='10.0.0.10/24', mac='00:00:00:00:00:10')
        h_edge = self.addHost('h_edge', ip='10.0.0.1/24', mac='00:00:00:00:00:01')
        h_fog = self.addHost('h_fog', ip='10.0.0.2/24', mac='00:00:00:00:00:02')
        h_cloud = self.addHost('h_cloud', ip='10.0.0.3/24', mac='00:00:00:00:00:03')

        info("*** Provisioning Realistic Links & Traffic Control Queues\n")
        # Local Sensor -> Edge switch link: High bandwidth, minimal latency
        self.addLink(h_sensors, s_edge, cls=TCLink, bw=100, delay='1ms', loss=0)
        self.addLink(h_edge, s_edge, cls=TCLink, bw=100, delay='1ms', loss=0)

        # Edge -> Fog intermediate link (Local Field Substation): 20Mbps, 10ms latency
        self.addLink(s_edge, s_fog, cls=TCLink, bw=20, delay='10ms', loss=0)
        self.addLink(h_fog, s_fog, cls=TCLink, bw=100, delay='2ms', loss=0)

        # Fog -> Cloud WAN Backhaul Link (Cellular 4G/Satellite to Cloud Data Center):
        # Constrained bandwidth (5Mbps), high latency (60ms), realistic jitter/packet loss (1%)
        self.addLink(s_fog, s_cloud, cls=TCLink, bw=5, delay='60ms', loss=1)
        self.addLink(h_cloud, s_cloud, cls=TCLink, bw=1000, delay='1ms', loss=0)

def run_sdn_simulation():
    setLogLevel('info')
    topo = SmartAgriSDNTopo()
    
    info("\n*** Initializing Mininet Network with OpenFlow 1.3...\n")
    net = Mininet(topo=topo, link=TCLink, switch=OVSSwitch)
    net.start()

    info("\n*** Network Topology Successfully Deployed!\n")
    info("Testing End-to-End Connectivity (pingall):\n")
    net.pingAll()

    h_sensors = net.get('h_sensors')
    h_edge = net.get('h_edge')
    h_fog = net.get('h_fog')
    h_cloud = net.get('h_cloud')

    info("\n============================================================\n")
    info("DEMONSTRATING EDGE COMPUTING BENEFIT & NETWORK CHARACTERISTICS\n")
    info("============================================================\n")

    info("\n1. Measuring Sensor-to-Edge Latency (Local Substation):\n")
    info(h_sensors.cmd(f"ping -c 3 {h_edge.IP()}"))

    info("\n2. Measuring Edge-to-Fog Latency (Regional Substation):\n")
    info(h_edge.cmd(f"ping -c 3 {h_fog.IP()}"))

    info("\n3. Measuring Fog-to-Cloud WAN Backhaul Latency (Constrained Link):\n")
    info(h_fog.cmd(f"ping -c 3 {h_cloud.IP()}"))

    info("\n*** Starting Interactive Mininet CLI. Type 'exit' to quit.\n")
    CLI(net)

    info("*** Stopping Network\n")
    net.stop()

if __name__ == '__main__':
    run_sdn_simulation()
