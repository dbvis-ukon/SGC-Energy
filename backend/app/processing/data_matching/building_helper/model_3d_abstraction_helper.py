import math
from collections import defaultdict

import numpy as np
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon
from shapely.geometry.base import BaseGeometry

from app.data_models.base_data_types import Coord3D
from app.local_logging import PRINT_WARN, PRINT_RESET
from app.processing.data_matching.cleaned_building_types import BuildingVolumeData, VolumePartData
from app.processing.data_parsing.building_model.building_model_types import Surface3DGeometryType, PlanarSurface

ROUNDING_CUTOFF = 2
AREA_MISMATCH_WARN_RATIO = 0.1
MIN_NORMAL_Z = 1e-6
MIN_NORMAL_XY = 1e-9
MAIN_FACE_MIN_SHARE = 0.15  # excludes small raised faces (stair towers, terraces) from eave
FLAT_ROOF_INCLINATION_THRESHOLD = 10.0  # must equal opt flat_roof_inclination_threshold


def volume_from_points(positions: list[float]) -> float:
    pts = np.array(positions).reshape(-1, 3)

    # Check if points are degenerate in any dimension
    ranges = pts.max(axis=0) - pts.min(axis=0)

    if ranges[2] < 1e-9:
        # Flat roof / 2D degenerate case — no volume
        return 0.0

    if np.any(ranges < 1e-9):
        # Degenerate in X or Y — try QJ joggle option as fallback
        try:
            hull = ConvexHull(pts, qhull_options='QJ')
            return hull.volume
        except Exception:
            return 0.0

    try:
        hull = ConvexHull(pts)
        return hull.volume
    except Exception:
        return 0.0


def _xy(ring: list[Coord3D]) -> list[tuple[float, float]]:
    return [(p[0], p[1]) for p in ring]


def projected_area_and_centroid_z(surface: PlanarSurface) -> tuple[float, float] | None:
    nx, ny, nz = surface["normal"]
    if abs(nz) < MIN_NORMAL_Z:
        return None
    poly = Polygon(_xy(surface["outer"]), [_xy(h) for h in surface["holes"]])
    if poly.area <= 0:
        return None
    c = poly.centroid
    return poly.area, (surface["plane_d"] - nx * c.x - ny * c.y) / nz


# inclination of a face in degrees from its normal
def inclination(surface: PlanarSurface) -> float:
    return math.degrees(math.acos(min(abs(surface["normal"][2]), 1.0)))


# height of the surface plane at (x, y)
def plane_z_at(surface: PlanarSurface, x: float, y: float) -> float:
    nx, ny, nz = surface["normal"]
    return (surface["plane_d"] - nx * x - ny * y) / nz


# split the xy projection into parts below / above z_cut
def split_at_height(surface: PlanarSurface, z_cut: float) -> tuple[BaseGeometry | None, BaseGeometry | None]:
    poly = Polygon(_xy(surface["outer"]), [_xy(h) for h in surface["holes"]])
    nx, ny, nz = surface["normal"]
    n_xy = float(np.hypot(nx, ny))
    if n_xy < MIN_NORMAL_XY:
        z = plane_z_at(surface, poly.centroid.x, poly.centroid.y)
        return (poly, None) if z <= z_cut else (None, poly)

    # half-plane of the xy projection where the face lies above z_cut
    u = np.array([nx, ny]) / n_xy
    c = (surface["plane_d"] - nz * z_cut) / n_xy
    toward_high = -u if nz > 0 else u
    cen = np.array([poly.centroid.x, poly.centroid.y])
    p0 = cen - u * (u @ cen - c)
    t = np.array([-u[1], u[0]])
    minx, miny, maxx, maxy = poly.bounds
    size = 10 * float(np.hypot(maxx - minx, maxy - miny)) + 1.0
    half = Polygon([p0 + t * size, p0 - t * size,
                    p0 - t * size + toward_high * size, p0 + t * size + toward_high * size])

    below, above = poly.difference(half), poly.intersection(half)
    return (None if below.is_empty else below), (None if above.is_empty else above)


# volume under the surface split into box (below eave) and roof (above eave)
def volumes_at_height(surface: PlanarSurface, ground: float, eave_height: float) -> tuple[float, float]:
    below, above = split_at_height(surface, ground + eave_height)
    box, roof = 0.0, 0.0
    if below is not None:
        box += below.area * max(plane_z_at(surface, below.centroid.x, below.centroid.y) - ground, 0.0)
    if above is not None:
        box += above.area * eave_height
        roof += above.area * (plane_z_at(surface, above.centroid.x, above.centroid.y) - ground - eave_height)
    return box, roof


def ground_levels(grounds: list[PlanarSurface]) -> tuple[dict[int, float], float]:
    sums: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for ground in grounds:
        res = projected_area_and_centroid_z(ground)
        if res is None:
            continue
        a, z = res
        sums[ground["part_id"]][0] += a
        sums[ground["part_id"]][1] += a * z

    per_part = {pid: az / a for pid, (a, az) in sums.items() if a > 0}
    total_a = sum(a for a, _ in sums.values())
    mean = sum(az for _, az in sums.values()) / total_a if total_a > 0 else 0.0
    return per_part, mean


def get_volume_data(model_building: Surface3DGeometryType, building_id: int) -> BuildingVolumeData:
    # --- Volumes and heights from roof surfaces (LoD2 is 2.5D) ---
    surfaces = model_building["surfaces"]
    ground_per_part, ground_mean = ground_levels(surfaces.get("ground", []))

    faces_by_part: dict[int, list[tuple[PlanarSurface, float]]] = defaultdict(list)
    for roof in surfaces.get("roof", []):
        res = projected_area_and_centroid_z(roof)
        if res is not None:
            faces_by_part[roof["part_id"]].append((roof, res[0]))

    box_volume, roof_volume, roof_xy_area, roof_rise_area = 0.0, 0.0, 0.0, 0.0
    negative_faces = 0
    parts: list[VolumePartData] = []
    for part_id, faces in faces_by_part.items():
        ground = ground_per_part.get(part_id, ground_mean)
        part_area = sum(a_xy for _, a_xy in faces)
        eaves = [(min(p[2] for p in f["outer"]) - ground, a_xy, inclination(f)) for f, a_xy in faces]
        negative_faces += sum(e < 0 for e, _, _ in eaves)
        part_incl = sum(a_xy * i for _, a_xy, i in eaves) / part_area

        main_eaves = [(e, i) for e, a_xy, i in eaves if a_xy >= MAIN_FACE_MIN_SHARE * part_area]
        pitched_eaves = [e for e, i in main_eaves if i >= FLAT_ROOF_INCLINATION_THRESHOLD]
        # a flat deck on a pitched part (mansard) must not set the eave
        if part_incl >= FLAT_ROOF_INCLINATION_THRESHOLD and pitched_eaves:
            eave_height = max(pitched_eaves)
        else:
            eave_height = max(e for e, _ in main_eaves) if main_eaves else max(e for e, _, _ in eaves)
        eave_height = max(eave_height, 0.0)

        part_roof_volume = 0.0
        for f, a_xy in faces:
            box, roof = volumes_at_height(f, ground, eave_height)
            box_volume += box
            part_roof_volume += roof
            roof_rise_area += a_xy * max(max(p[2] for p in f["outer"]) - ground - eave_height, 0.0)
        roof_volume += part_roof_volume
        roof_xy_area += part_area
        parts.append(VolumePartData(part_id=part_id,
                                    base_area=round(float(part_area), ROUNDING_CUTOFF),
                                    eave_height=round(float(eave_height), ROUNDING_CUTOFF),
                                    roof_volume=round(float(part_roof_volume), ROUNDING_CUTOFF),
                                    roof_type=model_building.get("part_roof_types", {}).get(part_id)))

    if negative_faces:
        print(f"{PRINT_WARN}building {building_id}: {negative_faces} roof faces below ground, clamped{PRINT_RESET}")

    base_area = model_building["geometry"].area
    if base_area > 0 and abs(roof_xy_area - base_area) / base_area > AREA_MISMATCH_WARN_RATIO:
        print(f"{PRINT_WARN}building {building_id}: roof xy area {roof_xy_area:.1f} "
              f"vs base area {base_area:.1f}{PRINT_RESET}")

    box_height = box_volume / roof_xy_area if roof_xy_area > 0 else 0.0
    roof_height = roof_rise_area / roof_xy_area if roof_xy_area > 0 else 0.0

    volume_data = BuildingVolumeData(
        box_volume=round(float(box_volume), ROUNDING_CUTOFF),
        roof_volume=round(float(roof_volume), ROUNDING_CUTOFF),
        box_height=round(float(box_height), ROUNDING_CUTOFF),
        roof_height=round(float(roof_height), ROUNDING_CUTOFF),
        total_height=round(float(box_height + roof_height), ROUNDING_CUTOFF),
        parts=parts,
    )

    assert volume_data["box_volume"] >= 0 and volume_data["roof_volume"] >= 0, "negative volumes"
    assert volume_data["box_height"] >= 0 and volume_data["roof_height"] >= 0 and volume_data[
        "total_height"] >= 0, "negative heights"

    return volume_data
