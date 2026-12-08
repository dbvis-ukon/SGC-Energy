# Global Graph Types for parsing and processing

from typing import NewType, TypedDict

# Python 3.12+ doesn't need TypeAlias, and we can define types with the 'type' keyword or the NewType() function

NodeId_int = NewType("NodeId_int", int)
EdgeId_int = NewType("EdgeId_int", int)

type Coord2D = tuple[float, float]
type Coord3D = tuple[float, float, float]

type CoordToNodeMap = dict[Coord2D, NodeId_int]
type NodeToCoordMap = dict[NodeId_int, Coord2D]

type NodePairIds = tuple[NodeId_int, NodeId_int]
type NodePairToEdgeMapType = dict[NodePairIds, EdgeId_int]
type NodeAdjacencyMap = dict[NodeId_int, set[NodeId_int]]


class BaseNode(TypedDict):
    node_id: NodeId_int
    coord: Coord2D


class BaseEdge(TypedDict):
    edge_id: EdgeId_int
    node_ids: NodePairIds
