"""Plan of the canal crossing. Station zero is the first frame's cab location.
Distances increase toward the camera. Elevations are measured from water level.
"""

from math import sin, cos, asin

RADIUS = 66.0
ZERO = asin(36.0 / RADIUS)
RAIL = 5.8
WIRE = 11.15


def at(s, offset=0.0):
    """Plan x, y. Positive offset is toward the cafe (inner rail)."""
    a = ZERO + s / RADIUS
    return 62 - (RADIUS - offset) * cos(a), 55 - (RADIUS - offset) * sin(a)
