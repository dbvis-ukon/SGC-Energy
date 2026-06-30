from typing import TypedDict

from app.processing.data_parsing.grid.grid_types.graph_types import NodeId_int, Coord, EdgeId_int, NodePairIds


class OSMNode(TypedDict):
    node_id: NodeId_int
    coord: Coord
    is_junction: bool


class OSMEdge(TypedDict):
    edge_id: EdgeId_int
    node_ids: NodePairIds
    type: str
