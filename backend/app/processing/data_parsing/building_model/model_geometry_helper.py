import math
from typing import Optional, Iterable

from pyproj import Transformer

from app.processing.data_parsing.building_model.building_model_types import Coord3D, Coord2D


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


def to_local_coord(
        point: Coord3D,
        origin: Coord3D,
        transformer: Transformer = None
) -> Coord3D:
    x, y, z = point
    ox, oy, oz = origin

    if transformer is not None:
        x, y = transformer.transform(x, y)

    return x - ox, y - oy, z - oz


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


def compute_plane_from_ring(ring: list[Coord3D]) -> tuple[Coord3D, float] | None:
    """
    Returns (unit_normal, d) for plane equation n·x + d = 0.
    Uses the first non-degenerate triplet.
    """
    if len(ring) < 3:
        return None

    p0 = ring[0]
    for i in range(1, len(ring) - 1):
        v1 = _sub(ring[i], p0)
        v2 = _sub(ring[i + 1], p0)
        n = _cross(v1, v2)
        n_hat = _normalize(n)
        if n_hat is not None:
            d = -_dot(n_hat, p0)
            return n_hat, d

    return None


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
