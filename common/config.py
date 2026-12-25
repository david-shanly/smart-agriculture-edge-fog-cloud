"""
Common configuration and thresholds for Smart Agriculture IoT System.
"""
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any

# Anomaly Thresholds for Smart Agriculture
SOIL_MOISTURE_CRITICAL_LOW = 20.0   # in %: drought danger
SOIL_MOISTURE_HIGH = 85.0           # in %: waterlogging danger
SOIL_TEMP_HIGH = 38.0               # in °C: root stress
SOIL_TEMP_LOW = 5.0                 # in °C: frost risk
AIR_TEMP_HIGH = 42.0                # in °C: extreme heat
AIR_HUMIDITY_LOW = 15.0             # in %: high evaporation risk

# Network Endpoints
DEFAULT_EDGE_URL = "http://edge-node:5001"
DEFAULT_FOG_URL = "http://fog-node:5002"
DEFAULT_CLOUD_URL = "http://cloud-server:5000"

@dataclass
class SensorReading:
    sensor_id: str
    zone_id: str
    timestamp: float
    soil_moisture: float     # Percentage (0-100%)
    soil_temperature: float  # Celsius
    air_temperature: float   # Celsius
    air_humidity: float      # Percentage (0-100%)
    battery_level: float     # Percentage (0-100%)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class AnomalyAlert:
    alert_id: str
    sensor_id: str
    zone_id: str
    timestamp: float
    anomaly_type: str
    severity: str            # 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    message: str
    raw_reading: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class FogTelemetrySummary:
    zone_id: str
    start_time: float
    end_time: float
    total_raw_readings: int
    anomalies_detected: int
    avg_soil_moisture: float
    min_soil_moisture: float
    max_soil_moisture: float
    avg_soil_temp: float
    avg_air_temp: float
    avg_air_humidity: float
    irrigation_triggered: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
