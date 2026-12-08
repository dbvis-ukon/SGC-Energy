import math
import re
from collections import defaultdict
from typing import Optional, TypedDict

import shapely
from shapely import LineString, MultiLineString
from shapely.geometry.base import BaseGeometry
from shapely.ops import nearest_points

from app.processing.data_matching.building_helper.model_3d_abstraction_helper import ROUNDING_CUTOFF
from app.processing.data_matching.cleaned_building_types import CleanBuildingData, OrientedSurfaceArea, \
    BuildingFrontData, FrontSource, PartFrontPosition
from app.processing.data_parsing.osm.osm_graph_types import OSMNode, OSMEdge

UNBLOCKED_MAX_RATIO = 0.25  # same threshold as the frontend portrait
WALL_GROUP_TOLERANCE_DEG = 20.0
FRONT_MAX_DEVIATION_DEG = 45.0
SIDE_MAX_DEVIATION_DEG = 45.0
NEIGHBOR_MIN_BLOCKED_SHARE = 0.25
FRONT_LINE_TOLERANCE = 1.0  # m behind the frontmost footprint point


class WallGroup(TypedDict):
    azimuth: float  # area-weighted circular mean [0°, 360°)
    area: float
    walls: list[OrientedSurfaceArea]


class StreetBearing(TypedDict):
    bearing: float  # azimuth from footprint centroid to nearest street point [0°, 360°)
    distance: float  # footprint to street [m]


def normalize_street(name: str) -> str:
    """Comparable key for a street name; drops anything from the first comma or digit."""
    key = re.split(r"[,\d]", name, maxsplit=1)[0].strip().lower()
    key = re.sub(r"str\.", "straße", key)
    key = key.replace("strasse", "straße")
    return re.sub(r"[\s\-]+", "", key)


def build_street_lines(osm_nodes: list[OSMNode], osm_edges: list[OSMEdge]) -> dict[str, MultiLineString]:
    """Merge all named OSM edges into one geometry per normalized street name."""
    coords = {n["node_id"]: n["coord"] for n in osm_nodes}
    segments: dict[str, list[LineString]] = defaultdict(list)

    for edge in osm_edges:
        name = edge.get("name")
        if not name:
            continue
        u, v = edge["node_ids"]
        segments[normalize_street(name)].append(LineString([coords[u], coords[v]]))

    return {key: MultiLineString(lines) for key, lines in segments.items()}


def get_street_bearing(
        building: CleanBuildingData,
        street_lines: dict[str, MultiLineString],
) -> Optional[StreetBearing]:
    """Bearing and distance from a building to its address street, None without a name match."""
    street = building["meta"]["address"]["street"]
    if not street:
        return None

    line = street_lines.get(normalize_street(street))
    if line is None:
        return None

    footprint = building["model"]["geometry"]
    centroid = footprint.centroid
    _, target = nearest_points(centroid, line)

    bearing = math.degrees(math.atan2(target.x - centroid.x, target.y - centroid.y)) % 360
    return StreetBearing(bearing=bearing, distance=footprint.distance(line))


def angle_diff(a: float, b: float) -> float:
    """Smallest absolute difference between two azimuths [0°, 180°]."""
    return abs((a - b + 180) % 360 - 180)


def _mean_azimuth(walls: list[OrientedSurfaceArea]) -> float:
    """Area-weighted circular mean of wall azimuths."""
    x = sum(w["area"] * math.sin(math.radians(w["orientation"])) for w in walls)
    y = sum(w["area"] * math.cos(math.radians(w["orientation"])) for w in walls)
    return math.degrees(math.atan2(x, y)) % 360


def group_unblocked_walls(building: CleanBuildingData) -> list[WallGroup]:
    """Cluster unblocked walls by azimuth, largest walls seed the groups; sorted by area."""
    walls = [w for w in building["surfaces"]["wall_area"]
             if (w["blocked_ratio"] or 0.0) < UNBLOCKED_MAX_RATIO and w["area"] > 0]

    groups: list[WallGroup] = []
    for wall in sorted(walls, key=lambda w: w["area"], reverse=True):
        group = next((g for g in groups
                      if angle_diff(g["azimuth"], wall["orientation"]) <= WALL_GROUP_TOLERANCE_DEG), None)
        if group is None:
            groups.append(WallGroup(azimuth=wall["orientation"], area=wall["area"], walls=[wall]))
            continue
        group["walls"].append(wall)
        group["area"] += wall["area"]
        group["azimuth"] = _mean_azimuth(group["walls"])

    return sorted(groups, key=lambda g: g["area"], reverse=True)


def get_front_group(groups: list[WallGroup], bearing: float) -> Optional[WallGroup]:
    """Wall group closest to the street bearing, None if none lies within the max deviation."""
    candidates = [g for g in groups if angle_diff(g["azimuth"], bearing) <= FRONT_MAX_DEVIATION_DEG]
    if not candidates:
        return None
    return min(candidates, key=lambda g: angle_diff(g["azimuth"], bearing))


def select_front_group(
        groups: list[WallGroup],
        street_bearing: Optional[StreetBearing],
) -> Optional[tuple[WallGroup, FrontSource]]:
    """Front group by street bearing, else the largest unblocked group; None without walls."""
    if street_bearing is not None:
        front = get_front_group(groups, street_bearing["bearing"])
        if front is not None:
            return front, "street"
    if groups:
        return groups[0], "largest_wall"
    return None


def side_blocked_share(walls: list[OrientedSurfaceArea], azimuth: float) -> float:
    """Area-weighted blocked ratio of all walls facing roughly the given azimuth."""
    side = [w for w in walls if w["area"] > 0 and angle_diff(w["orientation"], azimuth) <= SIDE_MAX_DEVIATION_DEG]
    total = sum(w["area"] for w in side)
    if total == 0:
        return 0.0
    return sum(w["area"] * (w["blocked_ratio"] or 0.0) for w in side) / total


def front_width(footprint: BaseGeometry, front_azimuth: float) -> float:
    """Extent along the front of the footprint vertices lying on the front line."""
    rad = math.radians(front_azimuth)
    coords = shapely.get_coordinates(footprint)
    depth = [x * math.sin(rad) + y * math.cos(rad) for x, y in coords]
    max_depth = max(depth)

    along = [x * math.cos(rad) - y * math.sin(rad)
             for (x, y), d in zip(coords, depth) if d >= max_depth - FRONT_LINE_TOLERANCE]
    return float(max(along) - min(along))


def part_front_positions(building: CleanBuildingData, front_azimuth: float) -> list[PartFrontPosition]:
    """Left/right and depth extent of every part's roof projection, seen from the street."""
    rad = math.radians(front_azimuth)
    points: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for roof in building["model"]["surfaces"].get("roof", []):
        for x, y, _ in roof["outer"]:
            # mirrored against front_width() so values grow to the right seen from the street
            points[roof["part_id"]].append((y * math.sin(rad) - x * math.cos(rad),
                                            -(x * math.sin(rad) + y * math.cos(rad))))

    if not points:
        return []
    left0 = min(a for pts in points.values() for a, _ in pts)
    depth0 = min(d for pts in points.values() for _, d in pts)

    positions: list[PartFrontPosition] = []
    for part_id, pts in sorted(points.items()):
        depth_min = min(d for _, d in pts)
        front = [a for a, d in pts if d <= depth_min + FRONT_LINE_TOLERANCE]
        positions.append(PartFrontPosition(
            part_id=part_id,
            left=round(min(a for a, _ in pts) - left0, ROUNDING_CUTOFF),
            right=round(max(a for a, _ in pts) - left0, ROUNDING_CUTOFF),
            front_left=round(min(front) - left0, ROUNDING_CUTOFF),
            front_right=round(max(front) - left0, ROUNDING_CUTOFF),
            depth_min=round(depth_min - depth0, ROUNDING_CUTOFF),
            depth_max=round(max(d for _, d in pts) - depth0, ROUNDING_CUTOFF),
            is_front=depth_min - depth0 <= FRONT_LINE_TOLERANCE,
        ))
    return positions


def determine_front(
        building: CleanBuildingData,
        street_lines: dict[str, MultiLineString],
) -> Optional[BuildingFrontData]:
    """Front azimuth, width and neighbors on all four sides; None without unblocked walls."""
    street_bearing = get_street_bearing(building, street_lines)
    selected = select_front_group(group_unblocked_walls(building), street_bearing)
    if selected is None:
        return None

    front, source = selected
    azimuth = front["azimuth"]
    walls = building["surfaces"]["wall_area"]

    return BuildingFrontData(
        azimuth=round(azimuth, ROUNDING_CUTOFF),
        width=round(front_width(building["model"]["geometry"], azimuth), ROUNDING_CUTOFF),
        neighbor_left=side_blocked_share(walls, azimuth + 90) >= NEIGHBOR_MIN_BLOCKED_SHARE,
        neighbor_right=side_blocked_share(walls, azimuth - 90) >= NEIGHBOR_MIN_BLOCKED_SHARE,
        neighbor_front=side_blocked_share(walls, azimuth) >= NEIGHBOR_MIN_BLOCKED_SHARE,
        neighbor_back=side_blocked_share(walls, azimuth + 180) >= NEIGHBOR_MIN_BLOCKED_SHARE,
        source=source,
        street_distance=None if street_bearing is None else round(street_bearing["distance"], ROUNDING_CUTOFF),
        parts=part_front_positions(building, azimuth),
    )


def update_fronts(
        clean_buildings: list[CleanBuildingData],
        osm_nodes: list[OSMNode],
        osm_edges: list[OSMEdge],
) -> list[CleanBuildingData]:
    """Set the front of every building from the OSM street names."""
    street_lines = build_street_lines(osm_nodes, osm_edges)
    for building in clean_buildings:
        building["front"] = determine_front(building, street_lines)
    return clean_buildings


if __name__ == "__main__":
    from app.processing.store.data_store import get_data_store

    DEBUG_BUILDING_IDS = [84]

    data_store = get_data_store()
    data_store.load_all()

    lines_by_street = build_street_lines(data_store.osm_nodes, data_store.osm_edges)
    buildings_by_id = {b["id"]: b for b in data_store.clean_building_data}

    for building_id in DEBUG_BUILDING_IDS:
        b = buildings_by_id[building_id]
        a = b["meta"]["address"]
        street_bearing = get_street_bearing(b, lines_by_street)
        print(f"\n#{building_id} {a['street']} {a['number']}{a['addendum']}: {street_bearing}")

        wall_groups = group_unblocked_walls(b)
        for g in wall_groups:
            print(f"    group az {g['azimuth']:6.1f}  area {g['area']:6.1f} m²  walls {len(g['walls'])}")

        selected = select_front_group(wall_groups, street_bearing)
        if selected is None:
            print("  front: None")
        else:
            front, source = selected
            print(f"  front: {front['azimuth']:.1f} ({source}), fallback would be {wall_groups[0]['azimuth']:.1f}")

            print("  all walls (rel = azimuth - front, +90 = left seen from street):")
            for w in sorted(b["surfaces"]["wall_area"], key=lambda w: (w["orientation"] - front["azimuth"]) % 360):
                rel = (w["orientation"] - front["azimuth"] + 180) % 360 - 180
                print(f"    rel {rel:7.1f}  az {w['orientation']:6.1f}  area {w['area']:6.1f} m²  "
                      f"blocked {w['blocked_ratio']}  part {w['part_id']}")

        result = determine_front(b, lines_by_street)
        print(f"  result: {result}")
        if result is not None:
            volume_parts = {p["part_id"]: p for p in b["volume"]["parts"]}
            for p in result["parts"]:
                v = volume_parts.get(p["part_id"], {})
                print(f"    part {p['part_id']}: left {p['left']:5.2f}  right {p['right']:5.2f}  "
                      f"front {p['front_left']:5.2f}..{p['front_right']:5.2f}  "
                      f"depth {p['depth_min']:5.2f}..{p['depth_max']:5.2f}  is_front {p['is_front']}  "
                      f"base {v.get('base_area')} m²  eave {v.get('eave_height')} m  roof {v.get('roof_type')}")
