#!/bin/bash
echo "===================================================================="
echo "  Smart Agriculture: Edge-Fog-Cloud IoT Architecture with Docker"
echo "===================================================================="
echo ""
echo "[1/3] Building and starting Edge, Fog, Cloud, and Sensor containers..."
docker compose up --build -d

echo ""
echo "[2/3] Checking container statuses..."
docker compose ps

echo ""
echo "[3/3] Deployment complete!"
echo "===================================================================="
echo "  Cloud Web Dashboard:       http://localhost:5000"
echo "  Edge Node API & Cache:     http://localhost:5001"
echo "  Fog Gateway API:           http://localhost:5002"
echo "===================================================================="
echo ""
echo "To view live logs:           docker compose logs -f"
echo "To stop containers:         docker compose down"
