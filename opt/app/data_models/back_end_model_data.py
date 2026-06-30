from typing import TypedDict, NewType, Optional, Literal, TypeAlias

from shapely.geometry.base import BaseGeometry


# These are all mirrored from the backend, don't change them!


########################################################################################################################
# General Coordinate Types

Coord2D: TypeAlias = tuple[float, float]
Coord3D: TypeAlias = tuple[float, float, float]

LOCALIZED_CRS = "EPSG:32632"  # UTM zone 32N, used for Konstanz, given in meters
WGS84_CRS = "EPSG:4326"  # Lat/lon, given by the WGS 84 standard, used by OSM and web tiles (for frontend)

########################################################################################################################
# Graph Specific Types

# types given by the original raw data:
LV_TRANSFORMER_KEY = "Secondary Substation: LV Distribution"
LV_DISTRIBUTION_KEY = "Secondary Substation: Star"
LV_CONSUMER_KEY = "Secondary Substation: Breaker"
# custom ones we add for use in graph topology:
LV_CONNECTION_KEY = "Secondary Substation: Sleeve"
LV_JUNCTION_KEY = "Secondary Substation: Junction"
LV_END_KEY = "Secondary Substation: Feeder End"

NodeId_int = NewType("NodeId_int", int)
EdgeId_int = NewType("EdgeId_int", int)
ClusterId_int = NewType("ClusterId_int", int)
HouseSpecId_int = NewType("HouseSpecId_int", int)

type NodePairIds = tuple[NodeId_int, NodeId_int]
type NodeAdjacencyMap = dict[NodeId_int, set[NodeId_int]]

class GridNode(TypedDict):
    sub_net_id: int
    node_id: NodeId_int
    name: str
    type: str
    coord: Coord2D


class GridEdge(TypedDict):
    sub_net_id: int
    edge_id: EdgeId_int
    cable_type: int
    node_ids: NodePairIds
    occurrence: int
    length: float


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


class BackendGridNetworkPayload(TypedDict):
    nodes: list[GridNode]
    edges: list[GridEdge]
    cables: list[CableType]




########################################################################################################################
# Cleaned Plot and Building Types

class CleanAddress(TypedDict):
    street: Optional[str]
    number: int  # can be -1 if no valid number is given
    addendum: Optional[str]


class BuildingMetaData(TypedDict):
    old_id: str
    use: str
    address: CleanAddress
    is_protected: bool  # base case false
    build_year: int  # can be -1
    name: Optional[str]
    descr: Optional[str]
    living_area: Optional[float]
    floors: Optional[int]
    iwu_type: Optional[str]
    iwu_age_class: Optional[str]


class OrientedSurfaceArea(TypedDict):
    area: float
    orientation: float  # degrees from north (Azimuth) [0°, 360°]
    inclination: float  # degrees from horizontal (Slope, Pitch) [0°, 90°]


class BuildingSurfaceAreas(TypedDict):
    base_area: float
    wall_area: list[OrientedSurfaceArea]
    roof_area: list[OrientedSurfaceArea]


SurfaceKind = Literal["roof", "wall", "ground"]


class PlanarSurface(TypedDict):
    surface_id: str
    building_id: int
    part_id: int  # >0 if we have building parts

    kind: SurfaceKind

    outer: list[Coord3D]
    holes: list[list[Coord3D]]

    normal: Coord3D
    plane_d: float  # used in point normal definition of a plane: normal * (p - plane_d) = 0, holds for all p on plane

    area: float
    bbox: tuple[float, float, float, float, float, float]


class TriMesh(TypedDict):
    positions: list[float]  # flat [x,y,z,...] in *local* coords (pos - anchor)
    indices: list[int]  # uint32 indices into vertex list (triangles)
    normals: list[float]  # optional; same length as positions


SurfaceCollection = dict[SurfaceKind, list[PlanarSurface]]
SurfaceMeshCollection = dict[SurfaceKind, TriMesh]

class GeoJSONGeometry(TypedDict):
    type: str
    coordinates: list[Coord2D]


class Base3DGeometryType(TypedDict):
    geometry: GeoJSONGeometry  # 2D ground level
    anchor: Coord3D  # global anchor copied for all
    grouped_mesh: SurfaceMeshCollection  # grouped meshes for this building (all parts)


class BuildingVolumeData(TypedDict):
    box_volume: float  # volume of the base rectangular block
    roof_volume: float  # volume of the roof shape (0 if flat)
    box_height: float  # height of the base block (ground to eave)
    roof_height: float  # vertical rise of the roof (0 if flat)
    total_height: float  # ground to ridge/apex


class CleanBuildingData(TypedDict):
    id: int
    meta: BuildingMetaData
    model: Base3DGeometryType  # used for rendering
    surfaces: BuildingSurfaceAreas  # used for further calculations
    volume: BuildingVolumeData


class PlotMetaData(TypedDict):
    old_id: str
    plot_id: str
    use: str
    name: Optional[str]
    descr: Optional[str]


class CleanPlotData(TypedDict):
    id: int
    meta: PlotMetaData
    model: GeoJSONGeometry
    house_buildings: list[int]
    auxiliary_buildings: list[int]



class BackendCleanedPlotDataPayload(TypedDict):
    plots: list[CleanPlotData]
    buildings: list[CleanBuildingData]


