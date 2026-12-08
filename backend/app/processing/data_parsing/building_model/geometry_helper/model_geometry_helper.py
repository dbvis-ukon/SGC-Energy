import math
from typing import Optional, Iterable

from pyproj import Transformer
from shapely.geometry.base import BaseGeometry

from app.data_models.base_data_types import Coord2D, Coord3D
from app.processing.data_parsing.building_model.building_model_types import RawSurface


def _sub(a: Coord3D, b: Coord3D) -> Coord3D:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _cross(a: Coord3D, b: Coord3D) -> Coord3D:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a: Coord3D, b: Coord3D) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(a: Coord3D) -> float:
    return math.sqrt(_dot(a, a))


def _normalize(a: Coord3D, eps: float = 1e-12) -> Optional[Coord3D]:
    n = _norm(a)
    if n < eps:
        return None
    return a[0] / n, a[1] / n, a[2] / n


def compute_origin(
        points: Iterable[Coord3D],
        transformer: Optional[Transformer] = None,
) -> Coord3D:
    xs = ys = 0.0
    zs_min = float("inf")
    count = 0

    for x, y, z in points:
        if transformer is not None:
            x, y = transformer.transform(x, y)

        xs += x
        ys += y
        zs_min = min(zs_min, z)
        count += 1

    if count == 0:
        raise ValueError("Cannot compute origin of empty point set")

    return xs / count, ys / count, zs_min


def compute_local_origin(
        surfaces: list[RawSurface],
        footprint: BaseGeometry,
        transformer: Optional[Transformer] = None,
) -> Coord3D:
    """x/y = footprint centroid (transformed once), z = lowest point of the building."""
    z_min = min(z for s in surfaces for _, _, z in s["exterior_3d"])
    c = footprint.centroid
    x, y = transformer.transform(c.x, c.y) if transformer is not None else (c.x, c.y)
    return x, y, z_min


def newell_vector(ring: list[Coord3D]) -> Coord3D:
    """
    Sum of edge cross products over the whole ring.
    Direction = polygon normal (right-hand rule on the winding),
    length    = 2 * polygon area. Works for concave rings.
    A repeated closing point contributes nothing, so open/closed rings both work.
    """
    ox, oy, oz = ring[0]  # relative coords for float stability
    nx = ny = nz = 0.0
    n = len(ring)
    for i in range(n):
        x1, y1, z1 = ring[i]
        x2, y2, z2 = ring[(i + 1) % n]
        x1, y1, z1 = x1 - ox, y1 - oy, z1 - oz
        x2, y2, z2 = x2 - ox, y2 - oy, z2 - oz
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    return nx, ny, nz


def polygon_normal(ring: list[Coord3D]) -> Optional[Coord3D]:
    return _normalize(newell_vector(ring))


def compute_plane_from_ring(ring: list[Coord3D]) -> tuple[Coord3D, float] | None:
    """Returns (unit_normal, d) with normal · p = d for points p on the plane."""
    n = polygon_normal(ring)
    if n is None:
        return None
    pts = ring[:-1] if len(ring) > 1 and ring[0] == ring[-1] else ring
    c = (
        sum(p[0] for p in pts) / len(pts),
        sum(p[1] for p in pts) / len(pts),
        sum(p[2] for p in pts) / len(pts),
    )
    return n, _dot(n, c)


def polygon_area(outer: list[Coord3D], holes: list[list[Coord3D]], normal: Coord3D) -> float:
    """True 3D area of a planar polygon, outer minus holes."""
    area = abs(_dot(newell_vector(outer), normal)) / 2
    for h in holes:
        area -= abs(_dot(newell_vector(h), normal)) / 2
    return max(area, 0.0)


def compute_bbox(points: list[Coord3D]) -> tuple[float, float, float, float, float, float]:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]
    return min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)


def polygon_area_projected(
        outer: list[Coord3D],
        holes: list[list[Coord3D]],
        normal: Coord3D,
) -> float:
    """
    Computes area by projecting onto the plane where the normal has the largest component.
    This is stable for planar-ish rings.
    """
    ax, ay, az = map(abs, normal)
    # choose projection that drops the largest component axis
    if ax >= ay and ax >= az:
        # drop x -> use (y,z)
        def proj(p: Coord3D) -> Coord2D:
            return p[1], p[2]
    elif ay >= ax and ay >= az:
        # drop y -> use (x,z)
        def proj(p: Coord3D) -> Coord2D:
            return p[0], p[2]
    else:
        # drop z -> use (x,y)
        def proj(p: Coord3D) -> Coord2D:
            return p[0], p[1]

    def area2(ring: list[Coord3D]) -> float:
        pts = [proj(p) for p in ring]
        # ensure closed ring behavior without duplicating last point requirement
        s = 0.0
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            s += x1 * y2 - x2 * y1
        return 0.5 * abs(s)

    a = area2(outer)
    for h in holes:
        a -= area2(h)
    return max(a, 0.0)
