from typing import TypedDict, Optional

from app.processing.data_parsing.grid.grid_types.graph_types import NodeId_int, Coord, EdgeId_int, NodePairIds


class StreetNode(TypedDict):
    node_id: NodeId_int
    coord: Coord
    degree: int


class StreetEdge(TypedDict):
    edge_id: EdgeId_int
    node_ids: NodePairIds
    type: str


class AbstractEdge(TypedDict):
    abstract_edge_id: EdgeId_int
    node_ids: tuple[NodeId_int, NodeId_int]
    original_edge_ids: list[EdgeId_int]


class HouseNode(StreetNode):
    plot_id: Optional[int]
    is_main: Optional[bool]
