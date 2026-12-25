import time
import requests
import logging
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger("EdgeCache")

class EdgeCDNStorage:
    """
    Lightweight Edge CDN / Cache with Time-To-Live (TTL).
    Caches high-demand static and semi-static assets (weather forecasts, crop reports)
    locally at the Edge to avoid repetitive WAN latency and WAN bandwidth consumption.
    """
    def __init__(self, upstream_cloud_url: str, default_ttl_sec: float = 30.0):
        self.upstream_cloud_url = upstream_cloud_url
        self.default_ttl = default_ttl_sec
        self.cache_store: Dict[str, Dict[str, Any]] = {}
        self.stats = {
            "hits": 0,
            "misses": 0,
            "saved_bandwidth_bytes": 0,
            "total_requests": 0
        }

    def get_asset(self, asset_key: str, upstream_path: str) -> Tuple[Dict[str, Any], str, float]:
        """
        Retrieves an asset.
        Returns: (data_dict, 'HIT' or 'MISS', latency_ms)
        """
        self.stats["total_requests"] += 1
        now = time.time()

        # Check if present and not expired in cache
        if asset_key in self.cache_store:
            entry = self.cache_store[asset_key]
            if now < entry["expires_at"]:
                self.stats["hits"] += 1
                estimated_size = len(str(entry["data"]).encode('utf-8'))
                self.stats["saved_bandwidth_bytes"] += estimated_size
                logger.info(f"Edge Cache HIT for '{asset_key}' (0 WAN traffic, latency < 1ms)")
                return entry["data"], "HIT", 0.8  # <1ms simulated edge latency

        # Cache MISS -> Fetch from upstream Cloud
        self.stats["misses"] += 1
        fetch_start = time.time()
        url = f"{self.upstream_cloud_url}{upstream_path}"
        try:
            logger.info(f"Edge Cache MISS for '{asset_key}'. Fetching from Cloud ({url})...")
            resp = requests.get(url, timeout=5.0)
            latency_ms = (time.time() - fetch_start) * 1000.0

            if resp.status_code == 200:
                data = resp.json()
                self.cache_store[asset_key] = {
                    "data": data,
                    "cached_at": now,
                    "expires_at": now + self.default_ttl
                }
                return data, "MISS", latency_ms
            else:
                return {"error": f"Upstream returned HTTP {resp.status_code}"}, "ERROR", latency_ms
        except Exception as e:
            latency_ms = (time.time() - fetch_start) * 1000.0
            logger.error(f"Error fetching '{asset_key}' from upstream Cloud: {e}")
            return {"error": str(e)}, "ERROR", latency_ms

    def get_stats(self) -> Dict[str, Any]:
        hit_ratio = (self.stats["hits"] / self.stats["total_requests"] * 100.0) if self.stats["total_requests"] > 0 else 0.0
        return {
            **self.stats,
            "hit_ratio_percent": round(hit_ratio, 2),
            "cached_keys_count": len(self.cache_store)
        }
