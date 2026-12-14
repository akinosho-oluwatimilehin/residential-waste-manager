import math
from dataclasses import dataclass
from typing import Iterable

import requests
from django.conf import settings


@dataclass
class RouteResult:
    """Provider-agnostic route response for driver guidance."""

    geojson: dict
    distance_m: float
    duration_s: float
    steps: list[dict]
    provider: str


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute approximate great-circle distance in meters between two WGS84 points."""
    radius = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class OSRMRoutingProvider:
    """Calculates driving routes via OSRM with a deterministic offline fallback."""

    def __init__(self, base_url: str | None = None, timeout: float = 6.0):
        self.base_url = (base_url or getattr(settings, "OSRM_BASE_URL", "https://router.project-osrm.org")).rstrip("/")
        self.timeout = timeout

    def calculate_route(self, waypoints: Iterable[tuple[float, float]]) -> RouteResult:
        """Accepts (lat, lng) pairs and returns GeoJSON geometry, distance, duration, and steps."""
        points = [(float(lat), float(lng)) for lat, lng in waypoints]
        if len(points) < 2:
            coords = [[lng, lat] for lat, lng in points]
            return RouteResult(
                geojson={"type": "LineString", "coordinates": coords},
                distance_m=0.0,
                duration_s=0.0,
                steps=[],
                provider="trivial",
            )

        coords_param = ";".join(f"{lng},{lat}" for lat, lng in points)
        url = f"{self.base_url}/route/v1/driving/{coords_param}"
        try:
            resp = requests.get(
                url,
                params={"overview": "full", "geometries": "geojson", "steps": "true"},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            payload = resp.json()
            routes = payload.get("routes") or []
            if routes:
                route = routes[0]
                steps = []
                for leg_index, leg in enumerate(route.get("legs", [])):
                    for step in leg.get("steps", []):
                        maneuver = step.get("maneuver", {})
                        steps.append(
                            {
                                "leg_index": leg_index,
                                "name": step.get("name") or "Unnamed road",
                                "distance_m": round(step.get("distance", 0.0), 1),
                                "duration_s": round(step.get("duration", 0.0), 1),
                                "maneuver_type": maneuver.get("type", ""),
                                "modifier": maneuver.get("modifier", ""),
                                "location": maneuver.get("location", []),
                            }
                        )
                return RouteResult(
                    geojson=route["geometry"],
                    distance_m=round(route.get("distance", 0.0), 1),
                    duration_s=round(route.get("duration", 0.0), 1),
                    steps=steps,
                    provider="osrm",
                )
        except (requests.RequestException, ValueError, KeyError):
            pass

        return self._fallback_route(points)

    def _fallback_route(self, points: list[tuple[float, float]]) -> RouteResult:
        """Compute direct-segment GeoJSON and estimated travel time when OSRM is unavailable."""
        total_distance = 0.0
        steps = []
        for idx in range(len(points) - 1):
            lat1, lng1 = points[idx]
            lat2, lng2 = points[idx + 1]
            seg_dist = haversine_m(lat1, lng1, lat2, lng2)
            total_distance += seg_dist
            # ~25 km/h (~6.94 m/s) urban average speed estimate
            seg_duration = seg_dist / 6.94
            steps.append(
                {
                    "leg_index": idx,
                    "name": f"Direct leg {idx + 1}",
                    "distance_m": round(seg_dist, 1),
                    "duration_s": round(seg_duration, 1),
                    "maneuver_type": "depart" if idx == 0 else "continue",
                    "modifier": "",
                    "location": [lng1, lat1],
                }
            )
        return RouteResult(
            geojson={
                "type": "LineString",
                "coordinates": [[lng, lat] for lat, lng in points],
            },
            distance_m=round(total_distance, 1),
            duration_s=round(total_distance / 6.94, 1),
            steps=steps,
            provider="fallback",
        )
