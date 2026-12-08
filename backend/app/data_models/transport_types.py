from typing import Optional, TypedDict

from app.data_models.base_data_types import Coord2D, Coord3D
from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge, \
    BuildingToStreetNodeLookup
from app.processing.data_matching.cleaned_building_types import BuildingMetaData, \
    BuildingSurfaceAreas, BuildingVolumeData, PlotMetaData, BuildingFrontData
from app.processing.data_parsing.building_model.building_model_types import SurfaceMeshCollection
from app.processing.data_parsing.grid.grid_types.graph_types import GridNode, GridEdge, CableType
from app.processing.data_parsing.photovoltaic_potential.pv_data_types import PvPotentialBaseData
from app.processing.data_parsing.tabula.tabula_types import TabulaBuildingData


class GeoJSONGeometry(TypedDict):
    type: str
    coordinates: list[list[Coord2D]]


# types returned by the data routes. for internal typing refer to respective parsing step

class Base3DGeometryTransportType(TypedDict):
    geometry: GeoJSONGeometry  # 2D ground level
    anchor: Coord3D  # for the meshes, so they only store relative/localized distances
    grouped_mesh: SurfaceMeshCollection  # grouped mesh for this building (all parts)


class Building3DMeshData(TypedDict):
    id: int
    alkis_id: str
    raw_address: str
    building_geometry: list[Base3DGeometryTransportType]


class CleanPlotDataTransportType(TypedDict):
    id: int
    meta: PlotMetaData
    model: GeoJSONGeometry  # used for rendering
    house_buildings: list[int]  # links to clean buildings
    auxiliary_buildings: list[int]  # ^^


class CleanBuildingDataTransportType(TypedDict):
    id: int
    meta: BuildingMetaData
    model: Base3DGeometryTransportType  # used for rendering
    surfaces: BuildingSurfaceAreas  # used for further calculations
    volume: BuildingVolumeData
    solar: list[PvPotentialBaseData]
    front: Optional[BuildingFrontData]


class CleanedPlotDataPayload(TypedDict):
    plots: list[CleanPlotDataTransportType]
    buildings: list[CleanBuildingDataTransportType]


class SimpleStreetPayload(TypedDict):
    nodes: list[StreetNode]
    edges: list[StreetEdge]
    map: BuildingToStreetNodeLookup


class GridNetworkPayload(TypedDict):
    nodes: list[GridNode]
    edges: list[GridEdge]
    cables: list[CableType]


class TabulaPayload(TypedDict):
    buildings: list[TabulaBuildingData]


class ProcessingResponsePayload(TypedDict):
    # scenario
    base_input_network: dict
    cluster_cost_functions: dict
    source_to_transformer: dict

    # retrofit
    retrofit_costs: list
    input_houses: list
    retrofit_measures_usual: list
    retrofit_measures_advanced: list

    # frontend specific
    merged_buildings: list
    clean_network_input: dict
    clean_street_network: dict
    precomputed_solutions: dict
