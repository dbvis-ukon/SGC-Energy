from typing import Optional, TypedDict

from app.data_models.base_data_types import NodeId_int, Coord2D, EdgeId_int, NodePairIds


class OSMNode(TypedDict):
    node_id: NodeId_int
    coord: Coord2D
    is_junction: bool


class OSMEdge(TypedDict):
    edge_id: EdgeId_int
    node_ids: NodePairIds
    type: str
    name: Optional[str]  # OSM "name" tag, matched against the building address
