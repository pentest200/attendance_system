import json
import os
from typing import Dict, Optional

from ..utils.logging import get_logger

logger = get_logger(__name__)

IP_GEO_URL = os.getenv("ATTENDANCE_IP_GEO_URL", "").strip()


def _ip_geo_lookup() -> Dict[str, Optional[float]]:
    if not IP_GEO_URL:
        return {"lat": None, "lon": None, "note": "IP geolocation disabled"}

    try:
        import urllib.request

        with urllib.request.urlopen(IP_GEO_URL, timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return {
                "lat": float(payload.get("lat")),
                "lon": float(payload.get("lon")),
                "note": "IP geolocation"
            }
    except Exception as exc:
        logger.info("IP geolocation failed: %s", exc)
        return {"lat": None, "lon": None, "note": "IP geolocation failed"}


def get_location() -> Dict[str, Optional[float]]:
    return _ip_geo_lookup()
