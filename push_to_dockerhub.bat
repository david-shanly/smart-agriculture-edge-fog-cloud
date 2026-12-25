@echo off
setlocal
echo ====================================================================
echo   Upload Smart Agriculture Images to Docker Hub
echo ====================================================================
echo.
set /p DOCKER_USER="Enter your Docker Hub username [default: davidshanlyv]: "
if "%DOCKER_USER%"=="" set DOCKER_USER=davidshanlyv

echo.
echo [*] Logging in to Docker Hub as %DOCKER_USER%...
docker login
if %errorlevel% neq 0 (
    echo.
    echo [!] Docker login failed or Docker Desktop is not running.
    echo Please make sure Docker Desktop is running and try again.
    pause
    exit /b %errorlevel%
)

echo.
echo [*] Building and tagging multi-tier microservice images...
docker build -t %DOCKER_USER%/agri-cloud:latest ./cloud
docker build -t %DOCKER_USER%/agri-fog:latest ./fog
docker build -t %DOCKER_USER%/agri-edge:latest ./edge
docker build -t %DOCKER_USER%/agri-sensor:latest ./sensor_generator

echo.
echo [*] Pushing images to Docker Hub repository...
docker push %DOCKER_USER%/agri-cloud:latest
docker push %DOCKER_USER%/agri-fog:latest
docker push %DOCKER_USER%/agri-edge:latest
docker push %DOCKER_USER%/agri-sensor:latest

echo.
echo ====================================================================
echo   Successfully published all 4 Smart Agriculture images to Docker Hub!
echo   Public Images:
echo     - %DOCKER_USER%/agri-cloud:latest
echo     - %DOCKER_USER%/agri-fog:latest
echo     - %DOCKER_USER%/agri-edge:latest
echo     - %DOCKER_USER%/agri-sensor:latest
echo ====================================================================
pause
