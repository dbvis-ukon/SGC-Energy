import math
from typing import get_args

import numpy as np
from scipy.spatial import ConvexHull

from app.processing.data_matching.plots.cleaned_building_types import OrientedSurfaceArea, BuildingSurfaceAreas, \
    BuildingVolumeData
from app.processing.data_parsing.building_model.building_model_types import Surface3DGeometryType, SurfaceKind

ROUNDING_CUTOFF = 2


def convert_surfaces(parsed_3d_data: Surface3DGeometryType) -> BuildingSurfaceAreas:
    curr_ground_area = parsed_3d_data["geometry"].area
    wall_areas: list[OrientedSurfaceArea] = []
    roof_areas: list[OrientedSurfaceArea] = []

    for curr_surface_kind in get_args(SurfaceKind):
        # print(curr_surface_kind)

        if curr_surface_kind == "ground":
            continue

        for planar_surface in parsed_3d_data["surfaces"][curr_surface_kind]:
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

            clean_surface = OrientedSurfaceArea(
                area=round(planar_surface_area, ROUNDING_CUTOFF),
                orientation=round(azimuth, ROUNDING_CUTOFF),
                inclination=round(inclination, ROUNDING_CUTOFF),
            )

            if curr_surface_kind == "wall":
                wall_areas.append(clean_surface)
            elif curr_surface_kind == "roof":
                roof_areas.append(clean_surface)
            else:
                print(f"wrong surface type: {curr_surface_kind}!")

    return BuildingSurfaceAreas(
        base_area=round(curr_ground_area, ROUNDING_CUTOFF),
        wall_area=wall_areas,
        roof_area=roof_areas,
    )


FLAT_ROOF_INCLINATION_THRESHOLD = 10.0  # degrees — below this = flat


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


def get_volume_data(model_building: Surface3DGeometryType) -> BuildingVolumeData:
    def get_mesh(kind: SurfaceKind):
        return model_building["grouped_mesh"].get(kind)

    def combined_positions_and_indices(kinds: list[SurfaceKind]) -> tuple[list[float], list[int]]:
        all_positions, all_indices = [], []
        offset = 0
        for kind in kinds:
            mesh = get_mesh(kind)
            if not mesh or not mesh["positions"]:
                continue
            all_positions.extend(mesh["positions"])
            all_indices.extend(i + offset for i in mesh["indices"])
            offset += len(mesh["positions"]) // 3
        return all_positions, all_indices

    def get_z(kind: SurfaceKind) -> np.ndarray:
        mesh = get_mesh(kind)
        if not mesh or not mesh["positions"]:
            return np.array([])
        return np.array(mesh["positions"]).reshape(-1, 3)[:, 2]

    # --- Heights ---
    roof_z = get_z("roof")
    all_z = np.concatenate([get_z(k) for k in get_args(SurfaceKind)])

    z_min = all_z.min()
    z_max = all_z.max()
    z_eave = roof_z.min() if len(roof_z) > 0 else z_max

    # --- Volumes directly from surface types ---
    box_pos, box_idx = combined_positions_and_indices(["ground", "wall"])
    roof_pos, roof_idx = combined_positions_and_indices(["roof"])

    box_volume = volume_from_points(box_pos)
    roof_volume = volume_from_points(roof_pos)

    volume_data = BuildingVolumeData(
        box_volume=round(float(box_volume), ROUNDING_CUTOFF),
        roof_volume=round(float(roof_volume), ROUNDING_CUTOFF),
        box_height=round(float(z_eave - z_min), ROUNDING_CUTOFF),
        roof_height=round(float(z_max - z_eave), ROUNDING_CUTOFF),
        total_height=round(float(z_max - z_min), ROUNDING_CUTOFF),
    )

    assert volume_data["box_volume"] >= 0 and volume_data["roof_volume"] >= 0, "negative volumes"
    assert volume_data["box_height"] >= 0 and volume_data["roof_height"] >= 0 and volume_data[
        "total_height"] >= 0, "negative heights"
    assert volume_data["box_volume"] >= volume_data["roof_volume"], "bigger roof volume"

    # print(volume_data)

    return volume_data
