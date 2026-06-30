from typing import TypedDict

from app.processing.data_clustering.cluster_types import Cluster
from app.processing.data_matching.plots.cleaned_building_types import BuildingMetaData, \
    BuildingSurfaceAreas, BuildingVolumeData, PlotMetaData
from app.processing.data_parsing.building_model.building_model_types import Coord2D, Coord3D, SurfaceMeshCollection
from app.processing.data_parsing.grid.grid_types.graph_types import GridEdge, CableTypeLookup, GridNode


class GeoJSONGeometry(TypedDict):
    type: str
    coordinates: list[Coord2D]


# types returned by the data routes. for internal typing refer to respective parsing step

class Base3DGeometryTransportType(TypedDict):
    geometry: GeoJSONGeometry  # 2D ground level
    anchor: Coord3D  # for the meshes, so they only store relative/localized distances
    grouped_mesh: SurfaceMeshCollection  # grouped mesh for this building (all parts)


class Building3DMeshData(TypedDict):
    id: int
    old_identifier: str
    raw_address: str
    building_geometry: list[Base3DGeometryTransportType]


class BuildingTransportType(TypedDict):
    building_models: list[Building3DMeshData]


class ModelDataPayload(TypedDict):
    nodes: list[GridNode]
    edges: list[GridEdge]
    clustering: list[Cluster]
    cable_type_map: CableTypeLookup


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


class CleanedDataPayload(TypedDict):
    plots: list[CleanPlotDataTransportType]
    buildings: list[CleanBuildingDataTransportType]
