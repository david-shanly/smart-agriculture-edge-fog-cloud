// Smart Agriculture Dashboard Client JS

// Theme Switcher (Default: Light Theme)
function initTheme() {
    const savedTheme = localStorage.getItem("theme") || "light";
    document.documentElement.setAttribute("data-theme", savedTheme);
    updateThemeBtn(savedTheme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute("data-theme") || "light";
    const nextTheme = currentTheme === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", nextTheme);
    localStorage.setItem("theme", nextTheme);
    updateThemeBtn(nextTheme);
}

function updateThemeBtn(theme) {
    const icon = document.getElementById("theme-icon");
    const text = document.getElementById("theme-text");
    if (!icon || !text) return;
    if (theme === "dark") {
        icon.innerText = "☀️";
        text.innerText = "Light Mode";
    } else {
        icon.innerText = "🌙";
        text.innerText = "Dark Mode";
    }
}
initTheme();

// Update live clock
function updateClock() {
    const now = new Date();
    document.getElementById("live-clock").innerText = now.toLocaleTimeString();
}
setInterval(updateClock, 1000);
updateClock();

// Fetch System Overview periodically
async function fetchOverview() {
    try {
        const resp = await fetch("/api/v1/cloud/overview");
        if (!resp.ok) return;
        const data = await resp.json();

        updateEdgeMetrics(data.edge);
        updateFogActuations(data.fog);
        updateKPIs(data);
    } catch (e) {
        console.error("Failed to fetch overview:", e);
    }
}

function updateKPIs(data) {
    if (data.edge && data.edge.metrics) {
        const m = data.edge.metrics;
        document.getElementById("kpi-reduction").innerText = `${m.bandwidth_reduction_percent}%`;
        document.getElementById("kpi-bandwidth-details").innerText = `Saved ${(m.bandwidth_saved_bytes / 1024).toFixed(1)} KB WAN data`;
        document.getElementById("kpi-raw-count").innerText = m.raw_readings_ingested.toLocaleString();
        document.getElementById("kpi-anomalies-count").innerText = m.anomalies_detected.toLocaleString();
    }

    if (data.edge && data.edge.edge_cdn_cache) {
        const c = data.edge.edge_cdn_cache;
        document.getElementById("kpi-cache-hits").innerText = c.hits;
        document.getElementById("kpi-cache-ratio").innerText = `Hit Ratio: ${c.hit_ratio_percent}% (${c.hits}/${c.total_requests})`;
    }
}

function updateEdgeMetrics(edge) {
    if (!edge) return;

    // Anomalies Feed
    const feed = document.getElementById("anomaly-feed");
    const anomalies = edge.latest_anomalies || [];
    document.getElementById("anomaly-badge").innerText = `${anomalies.length} Recent Alerts`;

    if (anomalies.length === 0) {
        feed.innerHTML = '<div class="empty-state">No anomalies detected yet. Sensor readings within normal bounds.</div>';
    } else {
        feed.innerHTML = anomalies.slice(-6).reverse().map(a => {
            const timeStr = new Date(a.timestamp * 1000).toLocaleTimeString();
            return `
                <div class="anomaly-item">
                    <div class="anomaly-top">
                        <span class="type">🚨 ${a.anomaly_type}</span>
                        <span class="time">${timeStr}</span>
                    </div>
                    <div class="anomaly-msg"><strong>${a.zone_id} (${a.sensor_id})</strong>: ${a.message}</div>
                </div>
            `;
        }).join("");
    }
}

function updateFogActuations(fog) {
    if (!fog) return;

    // Zones
    const zonesContainer = document.getElementById("zones-container");
    const zones = fog.zone_states || {};
    const zoneKeys = Object.keys(zones);

    if (zoneKeys.length === 0) {
        zonesContainer.innerHTML = '<div class="empty-state">Waiting for zone telemetry...</div>';
    } else {
        zonesContainer.innerHTML = zoneKeys.map(k => {
            const z = zones[k];
            const isIrrigating = z.irrigation_active;
            const isMisting = z.misting_active;
            const isHeating = z.frost_heater_active;

            let actuatorStatus = '<span class="actuator-idle">💤 All Actuators Standby</span>';
            if (isIrrigating) actuatorStatus = '<span class="actuator-active">💧 Irrigation Pump OPEN</span>';
            else if (isMisting) actuatorStatus = '<span class="actuator-active">🌫️ Canopy Misters ON</span>';
            else if (isHeating) actuatorStatus = '<span class="actuator-active">🔥 Soil Heaters ON</span>';

            return `
                <div class="zone-box">
                    <div class="zone-title">
                        <span>${z.zone_id}</span>
                        <span class="zone-health">Health: ${z.health_score || 100}%</span>
                    </div>
                    <div class="actuator-status">${actuatorStatus}</div>
                </div>
            `;
        }).join("");
    }

    // Actuations List
    const actFeed = document.getElementById("actuation-feed");
    const actuations = fog.recent_actuations || [];
    if (actuations.length === 0) {
        actFeed.innerHTML = '<div class="empty-state">No actuations triggered yet.</div>';
    } else {
        actFeed.innerHTML = actuations.slice(-5).reverse().map(act => {
            const t = new Date(act.timestamp * 1000).toLocaleTimeString();
            return `
                <div class="actuation-entry">
                    <span>⚡ <strong>${act.action}</strong> (${act.zone_id})</span>
                    <span style="color: #8e9bb5; font-family: monospace;">${t}</span>
                </div>
            `;
        }).join("");
    }
}

// Edge CDN Cache Interactive Tester
async function testEdgeCache(type) {
    const badge = document.getElementById("cache-hit-miss-badge");
    const latencyMeta = document.getElementById("cache-latency-meta");
    const output = document.getElementById("cache-json-output");

    badge.className = "cache-badge";
    badge.innerText = "FETCHING...";

    const startTime = performance.now();
    let endpoint = "/api/v1/edge/cache/weather-forecast";
    if (type === "wheat") endpoint = "/api/v1/edge/cache/crop-report?crop=wheat";
    else if (type === "vineyard") endpoint = "/api/v1/edge/cache/crop-report?crop=vineyard";

    // Call through proxy to Edge container port 5001 directly or via edge endpoint
    try {
        // Since Edge is at port 5001 on the host when exposed
        const edgeHost = window.location.hostname;
        const edgeUrl = `http://${edgeHost}:5001${endpoint}`;
        
        const resp = await fetch(edgeUrl);
        const data = await resp.json();
        const duration = (performance.now() - startTime).toFixed(1);

        const cacheHeader = resp.headers.get("X-Edge-Cache") || "HIT";
        const edgeTime = resp.headers.get("X-Response-Time-ms") || duration;

        if (cacheHeader === "HIT") {
            badge.className = "cache-badge hit";
            badge.innerText = "CACHE HIT (Local Edge Storage - 0 WAN)";
        } else {
            badge.className = "cache-badge miss";
            badge.innerText = "CACHE MISS (Fetched from Cloud Origin)";
        }

        latencyMeta.innerText = `Response Latency: ${edgeTime} ms | Round-trip: ${duration} ms`;
        output.innerText = JSON.stringify(data, null, 2);

        // Immediate refresh of KPI metrics
        fetchOverview();
    } catch (e) {
        // Fallback if cross-port fetch direct is blocked, fetch via local endpoint
        output.innerText = `Error contacting edge endpoint: ${e.message}. Note: Ensure port 5001 is accessible.`;
    }
}

// Start polling every 2 seconds
setInterval(fetchOverview, 2000);
fetchOverview();
