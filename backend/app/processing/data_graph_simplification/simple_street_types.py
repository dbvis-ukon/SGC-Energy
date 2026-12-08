from dataclasses import dataclass
from typing import TypedDict, Optional

import numpy as np
from shapely.geometry.base import BaseGeometry

from app.data_models.base_data_types import BaseNode, BaseEdge, EdgeId_int, NodeId_int


class StreetNode(BaseNode):
    degree: int


class StreetEdge(BaseEdge):
    type: str


class SegmentEdge(TypedDict):
    segment_edge_id: EdgeId_int
    node_ids: tuple[NodeId_int, NodeId_int]
    edge_ids: list[EdgeId_int]
    is_new: bool


class HouseNode(StreetNode):
    plot_id: Optional[int]
    is_main: Optional[bool]


type BuildingToStreetNodeLookup = dict[int, NodeId_int]  # clean_building_id -> node_id


class CycleInfo(TypedDict):
    index: int
    segment_edge_ids: set[EdgeId_int]
    polygon: BaseGeometry
    junction_node_ids: set[NodeId_int]
    edge_ids: set[EdgeId_int]
    collapsible: bool


class CycleCluster(TypedDict):
    cycle_indices: list[int]
    polygon: BaseGeometry
    segment_edge_ids: set[int]
    boundary_segment_edge_ids: set[int]  # used by exactly one cycle -> outer boundary of the cluster
    internal_segment_edge_ids: set[int]  # shared by two cycles -> lies inside the merged region
    edge_ids: set[EdgeId_int]
    boundary_edge_ids: set[EdgeId_int]
    junction_node_ids: set[NodeId_int]  # TODO: refine to nodes that attach to the outside


class ClusterJunctions(TypedDict):
    attachment: set[NodeId_int]  # has an edge leaving the cluster -> must stay connected
    boundary_only: set[NodeId_int]  # on the boundary, but all edges belong to the cluster -> can go
    internal: set[NodeId_int]  # not on the boundary at all -> can go


class BoundarySamples(TypedDict):
    points: np.ndarray


class VoronoiGraph(TypedDict):
    node_coords: np.ndarray  # (n, 2), only vertices inside the cluster polygon
    edges: list[tuple[int, int]]  # index pairs into node_coords
    edge_generators: list[tuple[int, int]]  # boundary sample indices that generated each edge
    samples: BoundarySamples


class ClusterPaths(TypedDict):
    node_coords: np.ndarray  # only nodes used by the paths
    edges: list[tuple[int, int]]  # index pairs into node_coords
    junction_to_node: dict[NodeId_int, int]  # street junction id -> index in node_coords


@dataclass
class IdAllocator:
    next_node_id: int
    next_edge_id: int

    def node(self) -> NodeId_int:
        nid = NodeId_int(self.next_node_id)
        self.next_node_id += 1
        return nid

    def edge(self) -> EdgeId_int:
        eid = EdgeId_int(self.next_edge_id)
        self.next_edge_id += 1
        return eid
