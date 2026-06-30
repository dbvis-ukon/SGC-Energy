from typing import Iterator

from geopandas import GeoDataFrame
from lxml.etree import _Element
from pyproj import Transformer
from shapely import Polygon
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry
from shapely.validation import make_valid

from app.processing.data_parsing.building_model.building_model_types import RawGMLSurfaceType, RawSurfaceDict, \
    Raw3DGeometryType, Coord3D
from app.processing.data_parsing.building_model.gml_helper import CURR_NAMESPACES, qname
from app.processing.data_parsing.building_model.model_geometry_helper import compute_origin


def print_tree(el, depth=0, max_depth=6):
    if depth > max_depth:
        return
    print("  " * depth + el.tag)
    for child in el:
        print_tree(child, depth + 1, max_depth)


def parse_poslist_3d(text: str) -> list[Coord3D]:
    vals = list(map(float, text.split()))
    return [
        (vals[i], vals[i + 1], vals[i + 2])
        for i in range(0, len(vals), 3)
    ]


def any_point_in_boundary(
        points_3d: list[Coord3D],
        boundary: GeoDataFrame,
) -> bool:
    if not points_3d:
        return False

    # 2D projection only
    points = [Point(x, y) for x, y, _ in points_3d]

    # very costly but the best way available
    points_gdf = GeoDataFrame(
        geometry=points,
        crs=boundary.crs,
    )

    return points_gdf.intersects(boundary.union_all()).any()


def extract_building_surfaces(
        building_el: _Element,
        boundary: GeoDataFrame,
) -> tuple[RawSurfaceDict | None, list[Coord3D]]:
    surfaces: RawSurfaceDict = {}
    all_points: list[Coord3D] = []

    surface_id: int = 0

    # IMPORTANT: search recursively to include BuildingParts
    for surface_el in building_el.findall(".//bldg:boundedBy/*", namespaces=CURR_NAMESPACES):
        _, surface_name = qname(surface_el)

        surface_type: RawGMLSurfaceType = (
            surface_name if surface_name.endswith("Surface")
            else "UnknownSurface"
        )

        if surface_type not in ["RoofSurface", "WallSurface", "GroundSurface", "ClosureSurface"]:
            print("Unknown boundary surface type for LOD2")

        rings: list[list[Coord3D]] = []

        # gml:posList
        for poslist in surface_el.findall(".//gml:posList", namespaces=CURR_NAMESPACES):
            if poslist.text:
                ring = parse_poslist_3d(poslist.text.strip())
                rings.append(ring)
                all_points.extend(ring)

        # gml:pos
        for pos in surface_el.findall(".//gml:pos", namespaces=CURR_NAMESPACES):
            if pos.text:
                ring = parse_poslist_3d(pos.text.strip())
                rings.append(ring)
                all_points.extend(ring)

        if len(rings) <= 0:
            print("no rings found (extracted)")
            continue

        surfaces.setdefault(surface_type, []).append({
            "surface_id": surface_id,
            "surface_type": surface_type,
            "rings_3d": rings,
        })

    # Boundary gate, decides if a building will be parsed further or excluded
    if not any_point_in_boundary(all_points, boundary):
        return None, []

    return surfaces, all_points


def polygon_from_ring_3d(
        ring_3d: list[Coord3D]
) -> Polygon | None:
    if len(ring_3d) < 3:
        return None

    coords_2d = [(x, y) for x, y, _ in ring_3d]

    poly = Polygon(coords_2d)

    if not poly.is_valid:
        poly = make_valid(poly)

    return poly if not poly.is_empty else None


def extract_ground_geometry(
        surfaces: RawSurfaceDict,
) -> BaseGeometry | None:
    """
    Very simple ground geometry extractor:
    - uses GroundSurface only
    - first ring only
    - exterior only
    """

    ground_surfaces = surfaces.get("GroundSurface")
    assert ground_surfaces, "no ground surfaces found"

    for surface in ground_surfaces:
        for ring in surface["rings_3d"]:
            poly = polygon_from_ring_3d(ring)
            if poly is not None:
                return poly

    return None


def iter_building_units(building_el: _Element) -> Iterator[_Element]:
    """
    Yield physical building units:
    - BuildingPart elements if they exist
    - otherwise just the Building itself
    """
    parts = building_el.findall(
        "bldg:consistsOfBuildingPart/bldg:BuildingPart",
        namespaces=CURR_NAMESPACES,
    )

    return parts if parts else [building_el]


def parse_building_models(
        building_el: _Element,
        boundary: GeoDataFrame,
        transformer: Transformer,
) -> list[Raw3DGeometryType]:
    building_models: list[Raw3DGeometryType] = []

    for unit_el in iter_building_units(building_el):
        surfaces, point_cloud = extract_building_surfaces(unit_el, boundary)

        if surfaces is None or len(point_cloud) == 0:
            continue  # unit outside boundary or invalid

        ground_geom = extract_ground_geometry(surfaces)

        if ground_geom is None:
            print(surfaces)
            continue

        curr_origin = compute_origin(point_cloud, transformer)

        building_models.append({
            "geometry": ground_geom,
            "surfaces": surfaces,
            "local_origin": curr_origin,
        })

    return building_models
