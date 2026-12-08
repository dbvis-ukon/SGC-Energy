from collections import defaultdict

import numpy as np
import shapely
from scipy.spatial import Voronoi
from shapely.geometry.base import BaseGeometry

from app.data_models.base_data_types import EdgeId_int, NodeId_int, Coord2D
from app.processing.data_graph_simplification.graph_helper.graph_debug_draw import draw_graph
from app.processing.data_graph_simplification.simple_street_types import SegmentEdge, StreetEdge, StreetNode, \
    CycleCluster, ClusterJunctions, BoundarySamples, VoronoiGraph


def classify_cluster_junctions(cluster: CycleCluster, node_to_edge_map) -> ClusterJunctions:
    attachment = {
        nid for nid in cluster["junction_node_ids"]
        if any(eid not in cluster["edge_ids"] for eid in node_to_edge_map[nid])
    }
    return ClusterJunctions(
        attachment=attachment,
        boundary_only=cluster["junction_node_ids"] - attachment,  # everything else gets removed
        internal=set(),
    )


def get_segment_polyline(
        segment_edge: SegmentEdge,
        edges_by_id: dict[EdgeId_int, StreetEdge],
        nodes_by_id: dict[NodeId_int, StreetNode],
) -> tuple[list[Coord2D], list[EdgeId_int]]:
    """Ordered coords and edge ids of a segment, walking from its first node to its second."""
    start, _end = segment_edge["node_ids"]
    remaining = set(segment_edge["edge_ids"])

    node_to_edges: dict[NodeId_int, list[EdgeId_int]] = defaultdict(list)
    for eid in remaining:
        a, b = edges_by_id[eid]["node_ids"]
        node_to_edges[a].append(eid)
        node_to_edges[b].append(eid)

    ordered_nodes = [start]
    ordered_edges: list[EdgeId_int] = []
    curr = start
    while remaining:
        eid = next(e for e in node_to_edges[curr] if e in remaining)
        remaining.remove(eid)
        a, b = edges_by_id[eid]["node_ids"]
        curr = b if a == curr else a
        ordered_nodes.append(curr)
        ordered_edges.append(eid)

    return [nodes_by_id[n]["coord"] for n in ordered_nodes], ordered_edges


def sample_cluster_boundary(polygon: BaseGeometry, spacing: float) -> BoundarySamples:
    points: list[np.ndarray] = []

    for ring in (polygon.exterior, *polygon.interiors):
        coords = np.asarray(ring.coords)
        for p0, p1 in zip(coords[:-1], coords[1:]):
            length = float(np.linalg.norm(p1 - p0))
            n = max(1, int(np.ceil(length / spacing)))
            for k in range(n):  # end point excluded, it is the start of the next piece
                points.append(p0 + (p1 - p0) * (k / n))

    return BoundarySamples(points=np.vstack(points) if points else np.empty((0, 2)))


def center_point_graph(cluster: CycleCluster, samples: BoundarySamples) -> VoronoiGraph:
    """Fallback for shapes too thin for a voronoi: a single node at the representative point."""
    p = cluster["polygon"].representative_point()
    return VoronoiGraph(
        node_coords=np.array([[p.x, p.y]], dtype=float),
        edges=[],
        edge_generators=[],
        samples=samples,
    )


def compute_inner_voronoi(
        cluster: CycleCluster,
        spacing: float = 1.0,
        debug: bool = False,
) -> VoronoiGraph:
    samples = sample_cluster_boundary(cluster["polygon"], spacing)
    points = samples["points"]
    if len(points) < 4:
        if debug:
            print("not enough samples for a voronoi, falling back to center point")
        return center_point_graph(cluster, samples)

    voronoi = Voronoi(points)

    if debug:
        draw_graph(voronoi.vertices, voronoi.ridge_vertices, polygon=cluster["polygon"], title="raw voronoi")

    # keep only vertices inside the cluster polygon, reindexed compactly
    inside = shapely.contains_xy(cluster["polygon"], voronoi.vertices[:, 0], voronoi.vertices[:, 1])
    old_to_new = np.full(len(voronoi.vertices), -1, dtype=int)
    old_to_new[inside] = np.arange(int(inside.sum()))

    edges: list[tuple[int, int]] = []
    edge_generators: list[tuple[int, int]] = []
    for (g0, g1), (v0, v1) in zip(voronoi.ridge_points, voronoi.ridge_vertices):
        if v0 < 0 or v1 < 0:
            continue  # infinite ridge
        if not (inside[v0] and inside[v1]):
            continue
        edges.append((int(old_to_new[v0]), int(old_to_new[v1])))
        edge_generators.append((int(g0), int(g1)))

    node_coords = voronoi.vertices[inside]

    if debug:
        draw_graph(node_coords, edges, polygon=cluster["polygon"], title="inner voronoi (filtered)")

    if len(edges) == 0:
        # shape too thin: no voronoi ridge lies fully inside, fall back to the old center point strategy
        if debug:
            print("no voronoi edges inside the cluster, falling back to center point")
        return center_point_graph(cluster, samples)

    return VoronoiGraph(
        node_coords=node_coords,
        edges=edges,
        edge_generators=edge_generators,
        samples=samples,
    )
