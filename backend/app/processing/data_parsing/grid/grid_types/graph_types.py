from enum import Enum
from typing import Optional, TypedDict

from app.data_models.base_data_types import BaseNode, BaseEdge, NodeId_int


class GridNode(BaseNode):
    sub_net_id: int
    name: str
    type: str


class GridEdge(BaseEdge):
    sub_net_id: int
    cable_type: int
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
    node_id_list: list[NodeId_int]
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
