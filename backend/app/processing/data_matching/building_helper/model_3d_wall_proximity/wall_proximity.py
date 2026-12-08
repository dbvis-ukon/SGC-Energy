import math
from typing import TypedDict, get_args, Optional

from numpy import dot
from shapely import Polygon

from app.processing.data_matching.building_helper.model_3d_abstraction_helper import ROUNDING_CUTOFF
from app.processing.data_matching.building_helper.model_3d_wall_proximity.footprint_proximity import ProximityIndex, \
    BuildingFootprint
from app.processing.data_matching.cleaned_building_types import CleanBuildingData, OrientedSurfaceArea, \
    BuildingSurfaceAreas
from app.processing.data_parsing.building_model.building_model_types import Coord3D, PlanarSurface, SurfaceCollection, \
    SurfaceKind


class ContributingNeighbors(TypedDict):
    building_id: int
    part_id: int


class WallBlockageResult(TypedDict):
    # surface_id: str
    building_id: int
    original_area: float
    blocked_area: float
    blocked_ratio: float
    contributing_neighbors: list[ContributingNeighbors]
    fully_blocked_early_exit: bool


def normalize(v: Coord3D) -> Coord3D:
    mag = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    if mag < 1e-9:
        raise ValueError(f"degenerate normal vector: {v}")
    return (v[0] / mag, v[1] / mag, v[2] / mag)


def dot(a: Coord3D, b: Coord3D) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Coord3D, b: Coord3D) -> Coord3D:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def signed_distance(p: Coord3D, normal: Coord3D, plane_d: float) -> float:
    """Signed distance of p from unit-normal plane n·x = d (positive along n)."""
    return dot(normal, p) - plane_d


def clip_ring_by_plane(ring: list[Coord3D], normal: Coord3D, plane_d: float, keep_side: int) -> list[Coord3D]:
    """Sutherland-Hodgman clip against n·x = d; keep_side=+1 keeps n·x >= d."""

    def signed(p: Coord3D) -> float:
        return signed_distance(p, normal, plane_d) * keep_side

    if len(ring) < 3:
        return []

    output: list[Coord3D] = []
    for i in range(len(ring)):
        curr, prev = ring[i], ring[i - 1]
        d_curr, d_prev = signed(curr), signed(prev)
        curr_inside, prev_inside = d_curr >= 0, d_prev >= 0

        if curr_inside != prev_inside:
            t = d_prev / (d_prev - d_curr)
            output.append(tuple(prev[k] + t * (curr[k] - prev[k]) for k in range(3)))
        if curr_inside:
            output.append(curr)

    return output


def clip_ring_by_slab(ring: list[Coord3D], normal: Coord3D, plane_d: float, distance: float) -> list[Coord3D]:
    """Keep the part of `ring` with |n·x - d| <= distance (two-sided: normals unreliable)."""
    clipped = clip_ring_by_plane(ring, normal, plane_d - distance, keep_side=+1)
    if len(clipped) < 3:
        return []
    return clip_ring_by_plane(clipped, normal, plane_d + distance, keep_side=-1)


def project_point_to_plane(p: Coord3D, normal: Coord3D, plane_d: float) -> Coord3D:
    dist = signed_distance(p, normal, plane_d)
    return (p[0] - dist * normal[0], p[1] - dist * normal[1], p[2] - dist * normal[2])


def get_plane_basis(normal: Coord3D) -> tuple[Coord3D, Coord3D]:
    """Arbitrary but consistent in-plane (u, v) basis for a given normal."""
    n = normalize(normal)
    helper = (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0.0, 0.0)
    u = normalize(cross(helper, n))
    v = normalize(cross(n, u))
    return u, v


def to_uv(p: Coord3D, origin: Coord3D, u: Coord3D, v: Coord3D) -> tuple[float, float]:
    rel = (p[0] - origin[0], p[1] - origin[1], p[2] - origin[2])
    return dot(rel, u), dot(rel, v)


def compute_wall_blockage(
        source_wall: PlanarSurface,
        candidate_walls: list[tuple[int, PlanarSurface]],  # (neighbor_building_id, neighbor_wall)
        max_distance: float = 0.5,
        angle_tolerance_deg: float = 45.0,
        area_eps: float = 1e-6,
) -> WallBlockageResult:
    # print(source_wall)
    source_area = source_wall["area"]

    if source_area < area_eps:
        print(f"WARNING: Source area too small for building: {source_wall["building_id"]}; {source_area}")
        return WallBlockageResult(
            # surface_id=source_wall["surface_id"],
            building_id=source_wall["building_id"],
            original_area=source_area,
            blocked_area=0.0,
            blocked_ratio=0.0,
            contributing_neighbors=[],
            fully_blocked_early_exit=False
        )

    origin = source_wall["outer"][0]
    u, v = get_plane_basis(source_wall["normal"])
    source_polygon_uv = Polygon([to_uv(p, origin, u, v) for p in source_wall["outer"]])

    cos_tolerance = math.cos(math.radians(angle_tolerance_deg))
    n_source = normalize(source_wall["normal"])

    blocked_union: Polygon | None = None
    contributing: list[ContributingNeighbors] = []
    fully_blocked = False

    for neighbor_building_id, neighbor_wall in candidate_walls:
        if (neighbor_wall["building_id"] == source_wall["building_id"]
                and neighbor_wall["part_id"] == source_wall["part_id"]):
            continue

        # orientation-agnostic parallel check - CityGML wall normals aren't guaranteed outward-consistent
        n_neighbor = normalize(neighbor_wall["normal"])
        if abs(dot(n_source, n_neighbor)) < cos_tolerance:
            continue

        clipped = clip_ring_by_slab(neighbor_wall["outer"], source_wall["normal"], source_wall["plane_d"], max_distance)
        if len(clipped) < 3:
            continue

        projected = [project_point_to_plane(p, source_wall["normal"], source_wall["plane_d"]) for p in clipped]
        neighbor_polygon_uv = Polygon([to_uv(p, origin, u, v) for p in projected])

        if not neighbor_polygon_uv.is_valid:
            neighbor_polygon_uv = neighbor_polygon_uv.buffer(0)
        if neighbor_polygon_uv.is_empty:
            continue

        intersection: Polygon = source_polygon_uv.intersection(neighbor_polygon_uv)
        if intersection.is_empty:
            continue

        contributing.append({"building_id": neighbor_wall["building_id"], "part_id": neighbor_wall["part_id"]})
        # union (not sum!) - this is what prevents double-counting overlapping neighbor contributions
        blocked_union = intersection if blocked_union is None else blocked_union.union(intersection)

        if blocked_union.area >= source_area - area_eps:
            fully_blocked = True
            break  # early exit: nothing more this wall can learn from further candidates

    blocked_area = blocked_union.area if blocked_union is not None else 0.0
    blocked_ratio = min(1.0, blocked_area / source_area)

    return WallBlockageResult(
        # surface_id=source_wall["surface_id"],
        building_id=source_wall["building_id"],
        original_area=round(source_area, 4),
        blocked_area=round(blocked_area, 4),
        blocked_ratio=round(blocked_ratio, 4),
        contributing_neighbors=contributing,
        fully_blocked_early_exit=fully_blocked,
    )


def setup_candidate_walls(
        curr_building_id: int,
        surface_lookup: dict[int, SurfaceCollection],
        proximity_index: ProximityIndex,
) -> list[tuple[int, PlanarSurface]]:
    # own walls too, so walls between parts block each other
    candidate_walls: list[tuple[int, PlanarSurface]] = [
        (curr_building_id, wall) for wall in surface_lookup[curr_building_id]["wall"]
    ]

    # Debug
    # plot_proximity_check(proximity_index, building_id=curr_building_id, buffer_distance=0.5)
    candidates: list[BuildingFootprint] = proximity_index.query_candidates(curr_building_id, 0.5)

    for candidate in candidates:
        curr_candidate_building_id: int = candidate["building_id"]
        # print("curr_candidate_building_id", curr_candidate_building_id)
        curr_surfaces: SurfaceCollection = surface_lookup[curr_candidate_building_id]

        for wall in curr_surfaces["wall"]:
            candidate_walls.append(tuple((curr_candidate_building_id, wall)))

    return candidate_walls


def simplify_surface(planar_surface: PlanarSurface, blocked: Optional[float] = None) -> OrientedSurfaceArea:
    planar_surface_area = planar_surface["area"]

    nx, ny, nz = planar_surface["normal"]

    # --- Inclination ---
    # arccos(|nz|) = angle between normal and vertical axis
    # = angle of surface from horizontal (0° = flat, 90° = wall)
    inclination = math.degrees(math.acos(min(1.0, abs(nz))))

    # --- Azimuth ---
    # Project normal onto horizontal plane → (nx, ny)
    # If nearly flat (nz ≈ ±1), azimuth is undefined → use 0
    horiz_mag = math.sqrt(nx ** 2 + ny ** 2)

    if horiz_mag < 1e-6:
        azimuth = 0.0  # flat surface, azimuth undefined
    else:
        # atan2 gives angle from +Y (north) toward +X (east)
        # atan2(x, y) because we want bearing: 0°=N, 90°=E, 180°=S, 270°=W
        azimuth = math.degrees(math.atan2(nx, ny)) % 360

    # print(curr_surface_kind)
    # print(planar_surface_area, inclination, azimuth)

    return OrientedSurfaceArea(
        part_id=planar_surface["part_id"],
        area=round(planar_surface_area, ROUNDING_CUTOFF),
        orientation=round(azimuth, ROUNDING_CUTOFF),
        inclination=round(inclination, ROUNDING_CUTOFF),
        blocked_ratio=blocked,
    )


def update_surfaces(
        clean_buildings: list[CleanBuildingData],
        surface_lookup: dict[int, SurfaceCollection],
        proximity_index: ProximityIndex,
):
    for clean_building in clean_buildings:

        curr_ground_area = clean_building["model"]["geometry"].area
        wall_areas: list[OrientedSurfaceArea] = []
        roof_areas: list[OrientedSurfaceArea] = []

        curr_building_id: int = clean_building["id"]
        # print("curr_building_id", curr_building_id)
        # Debug
        candidate_walls = setup_candidate_walls(curr_building_id, surface_lookup, proximity_index)

        for curr_surface_kind in get_args(SurfaceKind):
            # print(curr_surface_kind)

            if curr_surface_kind == "ground":
                continue

            for planar_surface in surface_lookup[curr_building_id][curr_surface_kind]:
                if planar_surface["is_closure"]:
                    continue

                if curr_surface_kind == "wall":
                    wall_blockage = compute_wall_blockage(planar_surface, candidate_walls)
                    clean_surface: OrientedSurfaceArea = simplify_surface(planar_surface,
                                                                          wall_blockage["blocked_ratio"])
                    wall_areas.append(clean_surface)
                elif curr_surface_kind == "roof":
                    clean_surface: OrientedSurfaceArea = simplify_surface(planar_surface)
                    roof_areas.append(clean_surface)
                else:
                    print(f"wrong surface type: {curr_surface_kind}!")

        building_surfaces = BuildingSurfaceAreas(
            base_area=round(curr_ground_area, ROUNDING_CUTOFF),
            wall_area=wall_areas,
            roof_area=roof_areas,
        )

        # print(building_surfaces)
        clean_buildings[curr_building_id]["surfaces"] = building_surfaces

    return clean_buildings


if __name__ == "__main__":
    from app.processing.store.data_store import get_data_store

    DEBUG_BUILDING_ID = 36

    data_store = get_data_store()
    data_store.load_all()

    # reconstruct surface_lookup + proximity_index from the already-matched clean building data,
    # instead of re-running match_data() from scratch
    surface_lookup: dict[int, SurfaceCollection] = {}
    proximity_index = ProximityIndex()

    for cb in data_store.clean_building_data:
        surface_lookup[cb["id"]] = cb["model"]["surfaces"]
        proximity_index.add_building(cb["id"], cb["model"])

    proximity_index.finalize()

    clean_building = next(cb for cb in data_store.clean_building_data if cb["id"] == DEBUG_BUILDING_ID)
    print(f"--- Building {DEBUG_BUILDING_ID} ---")
    print("address:", clean_building["meta"]["address"])
    print("stored wall_area:", clean_building["surfaces"]["wall_area"])

    candidate_walls = setup_candidate_walls(DEBUG_BUILDING_ID, surface_lookup, proximity_index)
    candidate_building_ids = sorted({bid for bid, _ in candidate_walls})
    print(f"\ncandidate neighbor building_ids: {candidate_building_ids} ({len(candidate_walls)} candidate walls total)")

    for i, wall in enumerate(surface_lookup[DEBUG_BUILDING_ID]["wall"]):
        print(f"\n--- wall #{i} (surface_id={wall['surface_id']}) ---")
        print("normal:", wall["normal"], "plane_d:", wall["plane_d"])
        print("area:", wall["area"], "bbox:", wall["bbox"])
        print("outer:", wall["outer"])
        print("holes:", wall["holes"])

        result = compute_wall_blockage(wall, candidate_walls)
        print("blockage result:", result)
