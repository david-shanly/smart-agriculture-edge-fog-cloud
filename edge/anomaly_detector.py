import uuid
import time
from typing import Dict, Any, Optional

SOIL_MOISTURE_CRITICAL_LOW = 20.0   # Drought threshold (%)
SOIL_MOISTURE_HIGH = 85.0           # Waterlogging threshold (%)
SOIL_TEMP_HIGH = 38.0               # Root stress threshold (°C)
SOIL_TEMP_LOW = 5.0                 # Frost danger threshold (°C)
AIR_TEMP_HIGH = 42.0                # Ambient heatwave threshold (°C)
AIR_HUMIDITY_LOW = 15.0             # Severe arid condition (%)

class EdgeAnomalyDetector:
    """
    Detects abnormal agricultural sensor conditions in real-time at the Edge layer.
    """
    @staticmethod
    def evaluate(reading: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        moisture = reading.get("soil_moisture", 50.0)
        soil_temp = reading.get("soil_temperature", 25.0)
        air_temp = reading.get("air_temperature", 25.0)
        air_hum = reading.get("air_humidity", 50.0)
        sensor_id = reading.get("sensor_id", "UNKNOWN")
        zone_id = reading.get("zone_id", "UNKNOWN")

        anomaly_type = None
        severity = "MEDIUM"
        message = ""

        # 1. Critical Soil Drought
        if moisture < SOIL_MOISTURE_CRITICAL_LOW:
            anomaly_type = "SOIL_DROUGHT_CRITICAL"
            severity = "CRITICAL"
            message = f"Severe soil drought detected ({moisture:.1f}%). Risk of crop wilting. Immediate irrigation needed."

        # 2. Waterlogging / Excessive Moisture
        elif moisture > SOIL_MOISTURE_HIGH:
            anomaly_type = "SOIL_WATERLOGGING"
            severity = "HIGH"
            message = f"Excessive soil moisture ({moisture:.1f}%). Risk of root rot and nutrient leaching."

        # 3. Frost Danger
        elif soil_temp < SOIL_TEMP_LOW or air_temp < 2.0:
            anomaly_type = "FROST_WARNING"
            severity = "CRITICAL"
            message = f"Sub-freezing / Frost risk (Soil: {soil_temp:.1f}°C, Air: {air_temp:.1f}°C). Protect sensitive crops."

        # 4. Heat Stress / Heatwave
        elif soil_temp > SOIL_TEMP_HIGH or air_temp > AIR_TEMP_HIGH:
            anomaly_type = "HEAT_STRESS_WARNING"
            severity = "HIGH"
            message = f"Extreme thermal stress (Soil: {soil_temp:.1f}°C, Air: {air_temp:.1f}°C). Transpiration collapse risk."

        # 5. Arid Flash Dehydration
        elif air_hum < AIR_HUMIDITY_LOW and air_temp > 35.0:
            anomaly_type = "ARID_FLASH_RISK"
            severity = "MEDIUM"
            message = f"High evaporation rate (Air Hum: {air_hum:.1f}%, Temp: {air_temp:.1f}°C)."

        if anomaly_type:
            return {
                "alert_id": f"ALT-{uuid.uuid4().hex[:8].upper()}",
                "sensor_id": sensor_id,
                "zone_id": zone_id,
                "timestamp": time.time(),
                "anomaly_type": anomaly_type,
                "severity": severity,
                "message": message,
                "raw_reading": reading
            }
        return None
