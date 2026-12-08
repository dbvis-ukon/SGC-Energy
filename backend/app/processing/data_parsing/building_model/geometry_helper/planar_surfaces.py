import math
from collections import defaultdict
from typing import Literal

import shapely
from shapely import Point
from shapely.geometry.base import BaseGeometry

from app.data_models.base_data_types import Coord3D
from app.local_logging import PRINT_ERR, PRINT_RESET
from app.processing.data_parsing.building_model.building_model_types import RawSurface, PlanarSurface, SurfaceKind, \
    Raw3DGeometryType, Surface3DGeometryType, SurfaceCollection
from app.processing.data_parsing.building_model.geometry_helper.model_geometry_helper import \
    compute_plane_from_ring, compute_bbox, _sub, polygon_normal, polygon_area
from app.processing.data_parsing.building_model.geometry_helper.triangulation import build_combined_mesh

OUTWARD_PROBE_DIST = 0.05  # m, offset used to test which side of a wall is outside
CLOSURE_INCLINATION_THRESHOLD_DEG = 45.0  # below → roof, above → wall


def map_surface_type(surface_type: str) -> SurfaceKind | Literal["closure"]:
    if surface_type == "RoofSurface":
        return "roof"
    if surface_type == "WallSurface":
        return "wall"
    if surface_type == "GroundSurface":
        return "ground"
    return "closure"  # we filtered earlier, so it can only be closure which we will classify further


def classify_closure_kind(normal: Coord3D) -> SurfaceKind:
    """
    Classifies a closure surface as roof or wall based on surface inclination.
    Inclination is the angle between the surface normal and the vertical axis.
    0° = horizontal (roof-like), 90° = vertical (wall-like).
    """
    _, _, nz = normal
    inclination = math.degrees(math.acos(min(1.0, abs(nz))))
    return "wall" if inclination >= CLOSURE_INCLINATION_THRESHOLD_DEG else "roof"


def wall_needs_flip(ring: list[Coord3D], normal: Coord3D, footprint: BaseGeometry) -> bool:
    """
    Probe a few cm in front of and behind the wall (2D). If the front is
    inside the footprint and the back is outside, the normal points inward.
    Ambiguous cases (both inside: walls between parts, set-back upper walls;
    both outside) are left untouched.
    """
    nx, ny, _ = normal
    h = math.hypot(nx, ny)
    if h < 1e-6:
        return False
    pts = ring[:-1] if ring[0] == ring[-1] else ring
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    dx, dy = nx / h * OUTWARD_PROBE_DIST, ny / h * OUTWARD_PROBE_DIST

    front_inside = footprint.contains(Point(cx + dx, cy + dy))
    back_inside = footprint.contains(Point(cx - dx, cy - dy))
    return front_inside and not back_inside


def raw_surface_to_planar_surface(
        surface: RawSurface,
        building_id: int,
        part_id: int,
        footprint: BaseGeometry,
        zeroed_origin: Coord3D,
) -> PlanarSurface | None:
    outer_w = surface["exterior_3d"]
    holes_w = surface["interiors_3d"]

    normal_w = polygon_normal(outer_w)
    if normal_w is None:
        return None

    kind = map_surface_type(surface["surface_type"])
    if kind == "closure":
        kind = classify_closure_kind(normal_w)

    flip = (
            (kind == "roof" and normal_w[2] < 0)
            or (kind == "ground" and normal_w[2] > 0)
            or (kind == "wall" and wall_needs_flip(outer_w, normal_w, footprint))
    )
    if flip:
        outer_w = outer_w[::-1]
        holes_w = [h[::-1] for h in holes_w]

    outer = [_sub(p, zeroed_origin) for p in outer_w]
    holes = [[_sub(p, zeroed_origin) for p in ring] for ring in holes_w]

    normal, d = compute_plane_from_ring(outer)  # can't be None, normal_w wasn't

    return PlanarSurface(
        surface_id=f"{building_id}_{surface['surface_id']}",
        building_id=building_id,
        part_id=part_id,
        kind=kind,
        is_closure=surface["surface_type"] == "ClosureSurface",
        outer=outer,
        holes=holes,
        normal=normal,
        plane_d=d,
        area=polygon_area(outer, holes, normal),
        bbox=compute_bbox(outer + [p for h in holes for p in h]),
    )


def process_building_model_surfaces(
        raw_model: Raw3DGeometryType,
        building_id: int,
        global_origin: Coord3D,
) -> Surface3DGeometryType:
    footprint = raw_model["geometry"]
    shapely.prepare(footprint)  # many point-in-polygon tests follow

    # x/y aligned to the global origin, z zeroed per building (ground = 0)
    zeroed_origin: Coord3D = (global_origin[0], global_origin[1], raw_model["local_origin"][2])

    # document order, so the first unit seen (normally the Building itself) gets part_id 0
    all_raw = sorted(
        (s for group in raw_model["surfaces"].values() for s in group),
        key=lambda s: s["surface_id"],
    )

    part_ids: dict[str, int] = {}
    surface_dict: SurfaceCollection = defaultdict(list)

    for raw in all_raw:
        part_id = part_ids.setdefault(raw["unit_id"], len(part_ids))
        planar = raw_surface_to_planar_surface(raw, building_id, part_id, footprint, zeroed_origin)
        if planar is None:
            print(
                f"{PRINT_ERR}!! building {building_id}: dropped surface {raw['surface_id']} ({raw['surface_type']}){PRINT_RESET}")
            continue
        surface_dict[planar["kind"]].append(planar)

    roof_types = raw_model.get("roof_types", {})
    return Surface3DGeometryType(
        surfaces=dict(surface_dict),
        part_roof_types={pid: roof_types.get(uid) for uid, pid in part_ids.items()},
        geometry=footprint,
        anchor=global_origin,
        grouped_mesh={kind: build_combined_mesh(lst) for kind, lst in surface_dict.items()},
    )
