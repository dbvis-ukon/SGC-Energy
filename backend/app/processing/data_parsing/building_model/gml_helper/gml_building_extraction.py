from typing import Optional

from lxml.etree import _Element
from shapely import Polygon, get_parts, union_all
from shapely.geometry.base import BaseGeometry
from shapely.validation import make_valid

from app.processing.data_parsing.boundary.boundary_types import BoundaryData
from app.processing.data_parsing.building_model.building_model_types import RawSurfaceDict, \
    Raw3DGeometryType, RawBuilding3DModelData, RawSurface
from app.processing.data_parsing.building_model.geometry_helper.model_geometry_helper import compute_local_origin
from app.processing.data_parsing.building_model.gml_helper.gml_property_extraction import build_id_lookup, \
    extract_alkis_id, extract_creation_date, extract_address, extract_roof_types
from app.processing.data_parsing.building_model.gml_helper.gml_surface_extraction import extract_lod2_surfaces, \
    print_report
from app.processing.data_parsing.building_model.gml_helper.gml_types import CURR_NAMESPACES

FOOTPRINT_CLOSING_TOLERANCES = (0.01, 0.05, 0.10)


def group_by_type(surfaces: list[RawSurface]) -> RawSurfaceDict:
    grouped: RawSurfaceDict = {}
    for s in surfaces:
        grouped.setdefault(s["surface_type"], []).append(s)
    return grouped


def _close(geom: BaseGeometry, tol: float) -> BaseGeometry:
    """Grow then shrink by `tol`: fuses parts closer than 2*tol, keeps corners sharp (mitre)."""
    return geom.buffer(tol, join_style="mitre").buffer(-tol, join_style="mitre")


def ground_footprint(ground_surfaces: list[RawSurface]) -> Optional[BaseGeometry]:
    """Union of all GroundSurface polygons as ONE flat 2D polygon (holes kept)."""
    polys = []
    for s in ground_surfaces:
        poly = Polygon(
            [(x, y) for x, y, _ in s["exterior_3d"]],
            [[(x, y) for x, y, _ in ring] for ring in s["interiors_3d"] if len(ring) >= 4],
        )
        if not poly.is_valid:
            poly = make_valid(poly)
        polys.extend(p for p in get_parts(poly) if p.geom_type in ("Polygon", "MultiPolygon"))

    if not polys:
        return None

    footprint = union_all(polys)
    if footprint.is_empty:
        return None
    if footprint.geom_type == "Polygon":
        return footprint

    for tol in FOOTPRINT_CLOSING_TOLERANCES:
        closed = _close(footprint, tol)
        if closed.geom_type == "Polygon":
            return closed

    # still disjoint after 10 cm: keep the largest piece, but make it visible
    parts = sorted(get_parts(closed), key=lambda p: p.area, reverse=True)
    print(f"!! footprint still has {len(parts)} parts after closing, "
          f"keeping largest; areas={[round(p.area, 2) for p in parts]} m²")
    return parts[0]


def parse_building_models(
        building_el: _Element,
        building_element_lookup: dict[str, _Element],
        boundary_geom: BaseGeometry,
) -> Optional[Raw3DGeometryType]:
    result = extract_lod2_surfaces(building_el, building_element_lookup)
    print_report(result, list_surfaces=False, only_errors=True)

    if not result.surfaces:
        return None

    grouped = group_by_type(result.surfaces)

    footprint = ground_footprint(grouped.get("GroundSurface", []))
    if footprint is None:
        print(f"!! {result.building_id}: no usable ground footprint")
        return None

    # boundary gate on the whole building, not per part
    if not footprint.intersects(boundary_geom):
        return None

    return {
        "geometry": footprint,
        "surfaces": grouped,
        "local_origin": compute_local_origin(result.surfaces, footprint),
        "roof_types": extract_roof_types(building_el),
    }


def parse_citygml_root(
        root: _Element,
        raw_buildings: list[RawBuilding3DModelData],
        boundary: BoundaryData,
):
    boundary_geom = boundary["geometry"]

    # some buildings reference other polygons for their own shapes...
    building_element_lookup: dict[str, _Element] = build_id_lookup(root)  # index of all elements

    # find the building tag encapsulating the remaining information
    buildings = root.findall(".//bldg:Building", namespaces=CURR_NAMESPACES)
    # print("building_candidate_num: " + str(len(buildings)))

    for building_el in buildings:
        new_id = len(raw_buildings)

        # extract directly accessible attributes from the building element
        alkis_id = extract_alkis_id(building_el)  # is an attribute and not child element
        creation_date = extract_creation_date(building_el)

        # parse addresses into known format for later matching
        curr_full_address = extract_address(building_el)
        # print(curr_full_address)

        # handle extracting the actual 3D data inside each building
        model: Raw3DGeometryType | None = parse_building_models(building_el,
                                                                building_element_lookup,
                                                                boundary_geom)
        if model is None:
            continue  # skip because it's probably outside boundary

        raw_record: RawBuilding3DModelData = {
            "id": new_id,
            "alkis_id": alkis_id,
            "created_at": creation_date,
            "raw_address": curr_full_address,
            "raw_building_model": model
        }

        raw_buildings.append(raw_record)
