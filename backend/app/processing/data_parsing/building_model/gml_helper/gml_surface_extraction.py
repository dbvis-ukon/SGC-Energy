"""
LOD2 hull surface extraction for a single CityGML building.

Scope:
- only semantic boundary surfaces (bldg:boundedBy/*) of the Building and ALL its
  BuildingParts (any nesting depth)
- only GroundSurface, RoofSurface, WallSurface, ClosureSurface
  (ClosureSurface is kept and reassigned to wall/roof later in the pipeline)
- only lod2 geometry (bldg:lod2MultiSurface etc.); anything else is dropped
- one RawSurface per gml:Polygon, exterior and holes kept apart

Nothing is filtered silently: everything that gets dropped or looks broken
ends up in the SurfaceExtractionReport, so a building can be debugged in isolation:

    id_index = build_id_index(root)              # once per GML file
    result = extract_lod2_surfaces(building_el, id_index)
    print_report(result)
"""

from collections import Counter
from dataclasses import dataclass, field

from lxml import etree
from lxml.etree import _Element

from app.data_models.base_data_types import Coord3D
from app.local_logging import PRINT_ERR, PRINT_RESET
from app.processing.data_parsing.building_model.building_model_types import RawSurface
from app.processing.data_parsing.building_model.gml_helper.gml_types import UNIT_TAGS, GML_ID, CURR_NAMESPACES, \
    POLYGON_TAG, XLINK_HREF, HULL_TYPES


# --------------------------------------------------------------------------- #
# Result / report
# --------------------------------------------------------------------------- #

@dataclass
class SurfaceExtractionReport:
    building_id: str
    surfaces: list[RawSurface] = field(default_factory=list)

    # everything that was skipped, with the reason, for debugging
    dropped_surface_types: Counter = field(default_factory=Counter)  # e.g. {"OuterFloorSurface": 2}
    dropped_geometry_props: Counter = field(default_factory=Counter)  # e.g. {"lod3MultiSurface": 4}
    issues: list[str] = field(default_factory=list)

    @property
    def counts(self) -> Counter:
        return Counter(s["surface_type"] for s in self.surfaces)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _localname(el: _Element) -> str:
    return etree.QName(el).localname


def _owning_unit_id(el: _Element) -> str:
    """gml:id of the nearest Building / BuildingPart above `el`."""
    p = el.getparent()
    while p is not None and p.tag not in UNIT_TAGS:
        p = p.getparent()
    return p.get(GML_ID, "unknown") if p is not None else "none"


def parse_ring(ring_el: _Element) -> list[Coord3D]:
    """
    Parse a gml:LinearRing. Supports
    - gml:posList                 (one element, all coordinates)
    - sequence of gml:pos         (one element per POINT, not per ring)
    - gml:coordinates             (legacy "x,y,z x,y,z")
    """
    poslist = ring_el.find("gml:posList", CURR_NAMESPACES)
    if poslist is not None and poslist.text:
        dim = int(poslist.get("srsDimension") or 3)
        vals = [float(v) for v in poslist.text.split()]
        if dim != 3 or len(vals) % 3 != 0:
            raise ValueError(
                f"posList srsDimension={dim} with {len(vals)} values (line {poslist.sourceline})")
        return [(vals[i], vals[i + 1], vals[i + 2]) for i in range(0, len(vals), 3)]

    pos_els = ring_el.findall("gml:pos", CURR_NAMESPACES)
    if pos_els:
        pts = [tuple(float(v) for v in p.text.split()) for p in pos_els if p.text]
        if any(len(p) != 3 for p in pts):
            raise ValueError(f"non-3D gml:pos in ring (line {ring_el.sourceline})")
        return pts

    coords = ring_el.find("gml:coordinates", CURR_NAMESPACES)
    if coords is not None and coords.text:
        return [tuple(float(v) for v in t.split(",")) for t in coords.text.split()]

    return []


def parse_polygon(poly_el: _Element) -> tuple[list[Coord3D], list[list[Coord3D]]]:
    ext = poly_el.find("gml:exterior/gml:LinearRing", CURR_NAMESPACES)
    exterior = parse_ring(ext) if ext is not None else []
    interiors = [parse_ring(r) for r in poly_el.findall("gml:interior/gml:LinearRing", CURR_NAMESPACES)]
    return exterior, interiors


def _lod2_polygons(
        surface_el: _Element,
        building_element_lookup: dict[str, _Element],
        report: SurfaceExtractionReport,
) -> list[_Element]:
    """
    Polygons of one semantic surface, taken only from its lod2* geometry
    properties. xlink:href references are resolved. Non-lod2 geometry is
    recorded as dropped.
    """
    polys: list[_Element] = []

    for prop in surface_el:
        if not isinstance(prop.tag, str):
            continue  # comment / processing instruction
        name = _localname(prop)
        if not name.startswith("lod"):
            continue  # gml:name, gml:description, ...
        if not name.startswith("lod2"):
            report.dropped_geometry_props[name] += 1
            continue

        for el in prop.iter(tag=etree.Element):
            if el.tag == POLYGON_TAG:
                polys.append(el)
            href = el.get(XLINK_HREF)
            if href:
                target = building_element_lookup.get(href.lstrip("#"))
                if target is None:
                    report.issues.append(f"unresolved xlink:href {href} (line {el.sourceline})")
                elif target.tag == POLYGON_TAG:
                    polys.append(target)
                else:
                    polys.extend(target.iter(POLYGON_TAG))

    return list(dict.fromkeys(polys))  # dedupe, keep document order


# --------------------------------------------------------------------------- #
# Main entry
# --------------------------------------------------------------------------- #

def extract_lod2_surfaces(building_el: _Element,
                          building_element_lookup: dict[str, _Element]) -> SurfaceExtractionReport:
    """
    Flat list of all LOD2 hull surfaces (ground, roof, wall, closure) of a
    building, including every BuildingPart at any depth.
    """
    report = SurfaceExtractionReport(building_id=building_el.get(GML_ID, "unknown"))

    for surface_el in building_el.iterfind(".//bldg:boundedBy/*", CURR_NAMESPACES):
        surface_type = _localname(surface_el)

        if surface_type not in HULL_TYPES:
            report.dropped_surface_types[surface_type] += 1
            continue

        polys = _lod2_polygons(surface_el, building_element_lookup, report)
        if not polys:
            report.issues.append(
                f"{surface_type} {surface_el.get(GML_ID)} has no lod2 polygons (line {surface_el.sourceline})"
            )
            continue

        unit_id = _owning_unit_id(surface_el)

        for poly in polys:
            try:
                exterior, interiors = parse_polygon(poly)
            except ValueError as e:
                report.issues.append(f"{surface_type} polygon {poly.get(GML_ID)}: {e}")
                continue

            # closed ring = at least 3 distinct points + repeated first point
            if len(exterior) < 4:
                report.issues.append(
                    f"{surface_type} polygon {poly.get(GML_ID)} has only {len(exterior)} exterior points "
                    f"(line {poly.sourceline})"
                )
                continue

            new_raw_surface: RawSurface = {
                "surface_id": len(report.surfaces),
                "surface_type": surface_type,  # type: ignore[typeddict-item]
                # we only want certain types and static type checking doesn't catch this
                "exterior_3d": exterior,
                "interiors_3d": interiors,
                "unit_id": unit_id,
            }

            report.surfaces.append(new_raw_surface)

    if report.counts["GroundSurface"] == 0:
        report.issues.append("building has no GroundSurface")
    if report.counts["WallSurface"] == 0:
        report.issues.append("building has no WallSurface")
    if report.counts["RoofSurface"] == 0:
        report.issues.append("building has no RoofSurface")

    return report


# --------------------------------------------------------------------------- #
# Debugging
# --------------------------------------------------------------------------- #

def print_report(report: SurfaceExtractionReport, list_surfaces: bool = False, only_errors: bool = False) -> None:
    if only_errors:
        if (report.dropped_surface_types or report.dropped_geometry_props) or len(report.issues) > 0:
            print(f"=== {report.building_id}: {len(report.surfaces)} surfaces {dict(report.counts)}")

            if report.dropped_surface_types:
                print(f"{PRINT_ERR}  dropped surface types: {dict(report.dropped_surface_types)}{PRINT_RESET}")
            if report.dropped_geometry_props:
                print(f"{PRINT_ERR}  dropped non-lod2 geometry: {dict(report.dropped_geometry_props)}{PRINT_RESET}")
            for issue in report.issues:
                print(f"PRINT_ERR  !! {issue}PRINT_RESET")
        # else do nothing
    else:
        print(f"=== {report.building_id}: {len(report.surfaces)} surfaces {dict(report.counts)}")

        per_unit = Counter((s["unit_id"], s["surface_type"]) for s in report.surfaces)
        for unit_id in dict.fromkeys(s["unit_id"] for s in report.surfaces):
            kinds = {t: n for (u, t), n in per_unit.items() if u == unit_id}
            print(f"  unit {unit_id}: {kinds}")

        if report.dropped_surface_types:
            print(f"PRINT_ERR  dropped surface types: {dict(report.dropped_surface_types)}PRINT_RESET")
        if report.dropped_geometry_props:
            print(f"PRINT_ERR  dropped non-lod2 geometry: {dict(report.dropped_geometry_props)}PRINT_RESET")
        for issue in report.issues:
            print(f"PRINT_ERR  !! {issue}PRINT_RESET")

        if list_surfaces:
            for s in report.surfaces:
                print(
                    f"    #{s['surface_id']:>3} {s['surface_type']:<15} unit={s['unit_id']} "
                    f"pts={len(s['exterior_3d'])} holes={len(s['interiors_3d'])}"
                )
