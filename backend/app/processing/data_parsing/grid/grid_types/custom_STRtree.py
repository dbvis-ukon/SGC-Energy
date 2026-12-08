from dataclasses import dataclass
from typing import Optional

from shapely.geometry import Point, LineString
from shapely.strtree import STRtree

from app.data_models.base_data_types import NodeId_int, Coord2D
from app.processing.data_parsing.grid.grid_geometry_categorization_helper import round_coords
from app.processing.data_parsing.grid.grid_types.graph_types import GridNode, PathSegment


def quantize_to_regular_bins(s_raw: float, line_length: float, snap_guard: float):
    """
    Quantize s_raw along [0,L] into:
      - 0 if within snap_guard of start
      - L if within snap_guard of end
      - otherwise to the nearest interior snap point spaced snap_guard apart
        from start, up to (L - snap_guard). The last segment may be shorter.
    """
    if s_raw <= snap_guard:
        return 0.0, "start"
    if s_raw >= line_length - snap_guard:
        return round(line_length, 2), "end"

    mid_len = max(0.0, line_length - 2 * snap_guard)
    if mid_len == 0.0:
        print("well it happened")
        # edge shorter than 2*guard: treat as nearest end, this should never hit but just to be safe
        return (0.0 if s_raw <= line_length / 2 else line_length), ("start" if s_raw <= line_length / 2 else "end")

    # how far into the mid region?
    offset = s_raw - snap_guard
    # integer bin index
    k = int(round(offset / snap_guard))
    # clamp so we don't overshoot the last usable snap point
    max_k = int(mid_len // snap_guard)
    k = min(max(k, 0), max_k)
    s_q = round(snap_guard + k * snap_guard, 2)  # so its centimeter precision
    return s_q, "mid"


@dataclass
class Endpoint:
    endpoint_id: int  # unique id within this index (monotonic)
    node_id: NodeId_int
    x: float
    y: float
    parent_part_id: int  # seg_edge_id of the part it comes from
    kind: str  # "stub" | "free"


@dataclass
class CorridorHit:
    endpoint_idx: int  # index into endpoint_index.endpoints / .points / .available
    attach_xy: Coord2D  # the point ON THE EDGE to connect to
    raw_distance: float  # distance from endpoint to the closest point on the line
    point_distance: float  # distance to the quantized point
    arc_length: float  # arc-length along edge from start
    attach_to: str  # 'start' | 'end' | 'mid'
    attach_node_id: Optional[NodeId_int] = None  # provided if you pass start/end ids


class EndpointIndex:
    """
    Static STRtree over endpoint Points + metadata and availability.
    Multiple endpoints may share the same node_id and/or coordinates.
    """

    def __init__(self, endpoints: list[Endpoint]):
        self.endpoints: list[Endpoint] = endpoints
        self.points: list[Point] = [Point(e.x, e.y) for e in endpoints]
        self.tree: STRtree = STRtree(self.points)
        self.available: list[bool] = [True] * len(endpoints)  # mark False when claimed

        # maps for convenience (note: many-to-one allowed)
        self.idxs_by_node_id: dict[NodeId_int, list[int]] = {}
        for i, e in enumerate(endpoints):
            self.idxs_by_node_id.setdefault(e.node_id, []).append(i)

    def edge_corridor_hits_by_coords(
            self,
            start_node_id: NodeId_int,
            end_node_id: NodeId_int,
            all_points: dict[NodeId_int, GridNode],
            eps: float,
            *,
            exclude_node_ids: Optional[set[NodeId_int]] = None,
            exclude_parent_part_ids: Optional[set[int]] = None,
            only_available: bool = True,
            snap_guard: float = 0.1,
    ) -> list[CorridorHit]:
        """
        Return all endpoints within epsilon of the segment, with the *foot* on the line.
        """

        start_xy: Coord2D = all_points[start_node_id]["coord"]
        end_xy: Coord2D = all_points[end_node_id]["coord"]

        line = LineString([start_xy, end_xy])
        full_line_length = line.length
        corridor = line.buffer(eps)

        j = self.tree.query([corridor], predicate="intersects")[1]
        if j.size == 0:
            # print("no query result")
            return []

        hits: list[CorridorHit] = []
        for idx in j.tolist():
            if only_available and not self.available[idx]:
                continue
            ep = self.endpoints[idx]
            if exclude_node_ids and ep.node_id in exclude_node_ids:
                continue
            if exclude_parent_part_ids and ep.parent_part_id in exclude_parent_part_ids:
                continue

            p = self.points[idx]
            # arc-length to the perpendicular foot
            dist_from_start_to_foot = float(line.project(p))  # distance from start to the closest point on the line
            raw_endpoint_dist = p.distance(line.interpolate(dist_from_start_to_foot))

            # acts like clustering or binning along the lines' length, so we don't create new points for each close endpoint
            quantized_dist_to_foot, attach_to = quantize_to_regular_bins(dist_from_start_to_foot, full_line_length,
                                                                         snap_guard)

            if attach_to == "start":
                attach_node_id = start_node_id
                point_dist = p.distance(Point(start_xy))
                attach_xy = start_xy
            elif attach_to == "end":
                attach_node_id = end_node_id
                point_dist = p.distance(Point(end_xy))
                attach_xy = end_xy
            else:  # 'mid'
                q = line.interpolate(quantized_dist_to_foot)  # get coord of the point on the line

                attach_xy = round_coords((q.x, q.y))  # a new point we later will have to add
                attach_node_id = None
                point_dist = p.distance(q)

            hits.append(CorridorHit(
                endpoint_idx=idx,
                attach_xy=attach_xy,
                raw_distance=raw_endpoint_dist,
                point_distance=point_dist,
                arc_length=quantized_dist_to_foot,
                attach_to=attach_to,
                attach_node_id=attach_node_id
            ))

        # Sort deterministically: along-edge, then nearer
        hits.sort(key=lambda h: (h.arc_length, h.point_distance, h.endpoint_idx))

        return hits


def build_endpoint_index(
        stubs: list[PathSegment],
        free: list[PathSegment],
        all_nodes: dict[NodeId_int, GridNode],
) -> EndpointIndex:
    """
    Build an endpoint index with:
      - stubs: only the FAR end (stubs are oriented landmark -> far)
      - free:  both start and end
    If multiple parts end at the same node_id/coord, each yields an Endpoint.
    """
    endpoints: list[Endpoint] = []
    eid = 0

    # Stubs: far end only (last node)
    for part in stubs:
        nid = NodeId_int(part["node_id_list"][-1])
        x, y = all_nodes[nid]["coord"]
        endpoints.append(Endpoint(
            endpoint_id=eid,
            node_id=nid,
            x=x,
            y=y,
            parent_part_id=part["part_id"],
            kind="stub",
        ))
        eid += 1

    # Free: both ends
    for part in free:
        n0, n1 = NodeId_int(part["node_id_list"][0]), NodeId_int(part["node_id_list"][-1])
        x0, y0 = all_nodes[n0]["coord"]
        x1, y1 = all_nodes[n1]["coord"]
        endpoints.append(Endpoint(
            endpoint_id=eid,
            node_id=n0,
            x=x0,
            y=y0,
            parent_part_id=part["part_id"],
            kind="free",
        ))
        eid += 1
        endpoints.append(Endpoint(
            endpoint_id=eid,
            node_id=n1,
            x=x1,
            y=y1,
            parent_part_id=part["part_id"],
            kind="free",
        ))
        eid += 1

    return EndpointIndex(endpoints)
