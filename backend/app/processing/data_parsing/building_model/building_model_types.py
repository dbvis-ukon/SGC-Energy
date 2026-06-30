from typing import TypedDict, Literal, TypeAlias, Optional

from shapely.geometry.base import BaseGeometry

Coord2D: TypeAlias = tuple[float, float]
Coord3D: TypeAlias = tuple[float, float, float]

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
]


class RawSurface(TypedDict):
    surface_id: int
    surface_type: RawGMLSurfaceType  # double encoding for easier access
    rings_3d: list[list[Coord3D]]


type RawSurfaceDict = dict[RawGMLSurfaceType, list[RawSurface]]


class Raw3DGeometryType(TypedDict):
    geometry: BaseGeometry  # 2D ground level
    surfaces: RawSurfaceDict  # raw CityGML surfaces
    local_origin: Coord3D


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


class Base3DGeometryType(TypedDict):
    geometry: BaseGeometry  # 2D ground level
    anchor: Coord3D  # global anchor copied for all
    grouped_mesh: SurfaceMeshCollection  # grouped meshes for this building (all parts)


class Surface3DGeometryType(Base3DGeometryType):
    surfaces: SurfaceCollection  # all normalized surfaces for this building(part)


class BaseBuilding3DModelData(TypedDict):
    id: int
    old_identifier: str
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
    raw_building_geometry: list[Raw3DGeometryType]


class SurfaceBuilding3DModelData(BaseBuilding3DModelData):
    building_geometry: list[Surface3DGeometryType]
