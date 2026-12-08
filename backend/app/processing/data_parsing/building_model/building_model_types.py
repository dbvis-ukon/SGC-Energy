from typing import TypedDict, Literal, Optional

from shapely.geometry.base import BaseGeometry

from app.data_models.base_data_types import Coord3D

RawGMLSurfaceType = Literal[
    "RoofSurface",
    "WallSurface",
    "GroundSurface",
    "ClosureSurface",  # this one gets used for reading the cityGML, but later gets assigned as either wall or roof
    "CeilingSurface",  # shouldn't come up, these are for LOD3 and LOD4
        # (https://www.citygmlwiki.org/upload/CityGML%202.0/FeatureCatalogue/html/brid__BoundarySurface.html)
    "OuterCeilingSurface",  # ^^
    "InteriorWallSurface",  # ^^
    "FloorSurface",  # ^^
    "OuterFloorSurface",  # ^^
    "UnknownSurface"  # Failure state
]


class RawSurface(TypedDict):
    surface_id: int
    surface_type: RawGMLSurfaceType  # double encoding for easier access
    exterior_3d: list[Coord3D]
    interiors_3d: list[list[Coord3D]]  # usually empty in BW LoD2
    unit_id: str  # gml:id of owning Building / BuildingPart


type RawSurfaceDict = dict[RawGMLSurfaceType, list[RawSurface]]


class Raw3DGeometryType(TypedDict):
    geometry: BaseGeometry  # 2D ground level
    surfaces: RawSurfaceDict  # raw CityGML surfaces
    local_origin: Coord3D
    roof_types: dict[str, Optional[str]]  # unit gml:id -> AdV roofType code


SurfaceKind = Literal["roof", "wall", "ground"]


class PlanarSurface(TypedDict):
    surface_id: str
    building_id: int
    part_id: int  # >0 if we have multiple building parts

    kind: SurfaceKind
    is_closure: bool  # virtual CityGML surface, not part of the thermal envelope

    outer: list[Coord3D]
    holes: list[list[Coord3D]]

    normal: Coord3D
    plane_d: float  # scalar d in point-normal form: normal * p = plane_d, holds for all p on the plane

    area: float
    bbox: tuple[float, float, float, float, float, float]


class TriMesh(TypedDict):
    positions: list[float]  # flat [x,y,z,...] in *local* coords (pos - anchor)
    indices: list[int]  # uint32 indices into vertex list (triangles)
    normals: list[float]  # optional; same length as positions


SurfaceCollection = dict[SurfaceKind, list[PlanarSurface]]
SurfaceMeshCollection = dict[SurfaceKind, TriMesh]


class Base3DGeometryType(TypedDict):
    geometry: BaseGeometry  # 2D ground level
    anchor: Coord3D  # global anchor copied for all
    grouped_mesh: SurfaceMeshCollection  # grouped meshes for this building (all parts)


class Surface3DGeometryType(Base3DGeometryType):
    surfaces: SurfaceCollection  # all normalized surfaces for this building(part)
    part_roof_types: dict[int, Optional[str]]  # part_id -> AdV roofType code


class BaseBuilding3DModelData(TypedDict):
    id: int
    alkis_id: str
    created_at: Optional[str]  # "core:creationDate" in original data
    raw_address: str  # "xal:ThoroughfareName" + "xal:ThoroughfareNumber"

    # height: float  # "bldg:measuredHeight" in original data
    # src_last_updated: str  # "Grundrissaktualitaet" in original data, always the same...
    # src_site_code: int # "DatenquelleLage" in original data, always the same...
    # area_code: str # "Gemeindeschluessel" in original data, always the same...
    # src_geometry_ref: str # "Geometrietyp2DReferenz" in original data, always the same...
    # src_ground_height: float  # "DatenquelleBodenhoehe" in original data, always the same...
    # src_roof_height: float  # "DatenquelleDachhoehe" in original data, always the same...


class RawBuilding3DModelData(BaseBuilding3DModelData):
    raw_building_model: Raw3DGeometryType


class SurfaceBuilding3DModelData(BaseBuilding3DModelData):
    building_geometry: Surface3DGeometryType  # single, like the raw side
