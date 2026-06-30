from enum import Enum
from typing import NewType, Optional, TypedDict

# Python 3.12+ doesn't need TypeAlias, and we can define types with the 'type' keyword or the NewType() function

NodeId_int = NewType("NodeId_int", int)
EdgeId_int = NewType("EdgeId_int", int)

# TODO: unify Coords so we have a "global" general type
type Coord = tuple[float, float]

type CoordToNodeMap = dict[Coord, NodeId_int]
type NodeToCoordMap = dict[NodeId_int, Coord]
type NodePairIds = tuple[NodeId_int, NodeId_int]
type NodePairToEdgeMapType = dict[NodePairIds, EdgeId_int]
type NodeAdjacencyMap = dict[NodeId_int, set[NodeId_int]]


class GridNode(TypedDict):
    sub_net_id: int
    node_id: NodeId_int
    name: str
    type: str
    coord: Coord


class GridEdge(TypedDict):
    sub_net_id: int
    edge_id: EdgeId_int
    cable_type: int
    node_ids: NodePairIds
    occurrence: int
    length: float


class PathSegmentKind(str, Enum):
    FULL = "full"
    STUB = "stub"
    FREE = "free"


class PathSegment(TypedDict):
    sub_net_id: int
    part_id: int
    cable_type: int
    node_id_list: list[int]
    kind: PathSegmentKind
    start_is_landmark: bool
    end_is_landmark: bool


class CableType(TypedDict):
    cable_id: int
    names: list[str]
    core_num: Optional[int]
    main_diameter: Optional[float]
    extra_diameter: Optional[float]
    has_extra_conductor: Optional[bool]
    ampacity_earth: float
    resistance: float
    reactance: float
    voltage: float
    rated_temperature_C: float


type CableTypeLookup = dict[int, CableType]

PlotId_str = NewType("PlotId_str", str)
BuildingId_str = NewType("BuildingId_str", str)

type NodeToPlotMapType = dict[NodeId_int, PlotId_str]
type NodeToBuildingsMapType = dict[NodeId_int, list[BuildingId_str]]
type PlotToNodeMapType = dict[PlotId_str, list[NodeId_int]]
type PlotToBuildingsMapType = dict[PlotId_str, list[BuildingId_str]]
