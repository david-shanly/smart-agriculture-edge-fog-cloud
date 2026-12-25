@echo off
setlocal
echo ====================================================================
echo   Run Smart Agriculture from Docker Hub
echo ====================================================================
echo.
set /p DOCKER_USER="Enter Docker Hub username [default: davidshanlyv]: "
if "%DOCKER_USER%"=="" set DOCKER_USER=davidshanlyv

echo.
echo [*] Pulling images from Docker Hub (%DOCKER_USER%)...
docker pull %DOCKER_USER%/agri-cloud:latest
docker pull %DOCKER_USER%/agri-fog:latest
docker pull %DOCKER_USER%/agri-edge:latest
docker pull %DOCKER_USER%/agri-sensor:latest

echo.
echo [*] Starting containers with docker-compose.hub.yml...
set DOCKER_USER=%DOCKER_USER%
docker compose -f docker-compose.hub.yml up -d

echo.
echo ====================================================================
echo   All services are up and running!
echo   Cloud Web Dashboard:   http://localhost:5000
echo   Edge Node API:         http://localhost:5001
echo   Fog Gateway API:       http://localhost:5002
echo ====================================================================
echo To stop containers: docker compose -f docker-compose.hub.yml down
echo.
pause
