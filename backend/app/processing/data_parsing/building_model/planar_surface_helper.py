import math
from collections import defaultdict
from typing import Literal

from pyproj import Transformer

from app.processing.data_parsing.building_model.building_model_types import Raw3DGeometryType, \
    PlanarSurface, RawSurface, Coord3D, SurfaceKind, Surface3DGeometryType, TriMesh, SurfaceCollection, \
    SurfaceMeshCollection
from app.processing.data_parsing.building_model.model_geometry_helper import to_local_coord, \
    compute_plane_from_ring, compute_bbox, polygon_area_projected
from app.processing.data_parsing.building_model.triangulation_helper import build_combined_mesh


def map_surface_type(surface_type: str) -> SurfaceKind | Literal["closure"]:
    if surface_type == "RoofSurface":
        return "roof"
    if surface_type == "WallSurface":
        return "wall"
    if surface_type == "GroundSurface":
        return "ground"
    return "closure"  # we filtered earlier, so it can only be closure which we will classify further


CLOSURE_INCLINATION_THRESHOLD_DEG = 45.0  # below → roof, above → wall


def classify_closure_kind(normal: Coord3D) -> SurfaceKind:
    """
    Classifies a closure surface as roof or wall based on surface inclination.
    Inclination is the angle between the surface normal and the vertical axis.
    0° = horizontal (roof-like), 90° = vertical (wall-like).
    """
    _, _, nz = normal
    inclination = math.degrees(math.acos(min(1.0, abs(nz))))
    return "wall" if inclination >= CLOSURE_INCLINATION_THRESHOLD_DEG else "roof"


def raw_surface_to_planar_surface(
        surface: RawSurface,
        building_id: int,
        part_id: int,
        local_origin: Coord3D,
        global_origin: Coord3D,
        transformer: Transformer,
) -> PlanarSurface | None:
    kind = map_surface_type(surface["surface_type"])

    rings = surface["rings_3d"]
    if not rings or len(rings[0]) < 3:
        print("invalid rings found")
        return None

    outer_world = rings[0]
    holes_world = rings[1:]

    # we have a baseline for each building (local_origin), but want all buildings on the same plane later (flat 2D map)
    # thus we need to subtract the current local origin, but only for the z dimension, x and y are just realigned
    zeroed_origin: Coord3D = (
        global_origin[0],
        global_origin[1],
        local_origin[2],
    )
    # thus the ground always starts at 0, and we effectively wipe the ground height information here when to_local_coord

    outer = [to_local_coord(p, zeroed_origin, transformer) for p in outer_world]
    holes = [[to_local_coord(p, zeroed_origin, transformer) for p in ring] for ring in holes_world]

    plane = compute_plane_from_ring(outer)
    if plane is None:
        return None
    normal, d = plane

    # classify for closure and assign it a SurfaceKind, like all others
    if kind == "closure":
        kind = classify_closure_kind(normal)

    # enforce consistent normal direction
    # roofs point upwards in local coords
    if kind == "roof" and normal[2] < 0:
        outer.reverse()
        holes = [h[::-1] for h in holes]
        normal = (-normal[0], -normal[1], -normal[2])
        d = -d

    # for ground, we want downward normals
    if kind == "ground" and normal[2] > 0:
        outer.reverse()
        holes = [h[::-1] for h in holes]
        normal = (-normal[0], -normal[1], -normal[2])
        d = -d

    all_pts = outer + [p for h in holes for p in h]
    bbox = compute_bbox(all_pts)

    area = polygon_area_projected(outer, holes, normal)

    planar_surface = PlanarSurface(
        surface_id=str(surface["surface_id"]),
        building_id=building_id,
        part_id=part_id,
        kind=kind,
        outer=outer,
        holes=holes,
        normal=normal,
        plane_d=d,
        area=area,
        bbox=bbox,
    )

    return planar_surface


def process_building_model_surfaces(
        raw_building_models: list[Raw3DGeometryType],
        building_id: int,
        global_origin: Coord3D,
        transformer: Transformer,
) -> list[Surface3DGeometryType]:
    processed_buildings: list[Surface3DGeometryType] = []

    part_id: int = 0

    for curr_idx, raw_building_model in enumerate(raw_building_models):

        local_origin = raw_building_model["local_origin"]

        curr_surface_dict = raw_building_model["surfaces"]
        surface_dict: SurfaceCollection = defaultdict(list)
        mesh_dict: SurfaceMeshCollection = {}

        for (surface_type, surfaces) in curr_surface_dict.items():
            for surface in surfaces:
                processed = raw_surface_to_planar_surface(
                    surface=surface,
                    building_id=building_id,
                    part_id=part_id,
                    local_origin=local_origin,
                    global_origin=global_origin,
                    transformer=transformer,
                )
                if processed is not None:
                    surface_dict[processed["kind"]].append(processed)
                else:
                    print("faulty surface found")
                    print(surface)

        for (surface_kind, planar_surfaces_list) in surface_dict.items():
            grouped_mesh: TriMesh = build_combined_mesh(
                planar_surfaces_list,
                global_origin,
            )
            mesh_dict[surface_kind] = grouped_mesh

        new_building = Surface3DGeometryType(
            surfaces=surface_dict,
            geometry=raw_building_model["geometry"],
            anchor=global_origin,
            grouped_mesh=mesh_dict,
        )

        part_id += 1

        processed_buildings.append(new_building)

    return processed_buildings
