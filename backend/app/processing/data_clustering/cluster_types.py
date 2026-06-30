from typing import NewType, TypedDict

from app.processing.data_parsing.grid.grid_types.graph_types import NodeId_int, EdgeId_int

ClusterId_int = NewType("ClusterId_int", int)

class Cluster(TypedDict):
    id: ClusterId_int
    name: str
    providers: list[NodeId_int]
    consumers: list[NodeId_int]
    trans_nodes: list[NodeId_int]
    house_edges: list[EdgeId_int]
    feeder_edges: list[EdgeId_int]
    sub_comp_num: int
