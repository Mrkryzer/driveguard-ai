"""Point-in-polygon test for configurable window boundaries.

Coordinates are normalized from 0 to 1. The ray-cast result is exact for the
polygon the administrator saved. It is not a depth estimate.
"""

from __future__ import annotations


def point_in_polygon(x: float, y: float, polygon: list) -> bool:
    if len(polygon) < 3:
        return False
    inside = False
    j = len(polygon) - 1
    for i, point in enumerate(polygon):
        xi, yi = float(point[0]), float(point[1])
        xj, yj = float(polygon[j][0]), float(polygon[j][1])
        intersects = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def crossed_regions(x: float, y: float, regions: dict) -> list[str]:
    hits = []
    for name, polygon in regions.items():
        if point_in_polygon(x, y, polygon):
            hits.append(name)
    return hits
