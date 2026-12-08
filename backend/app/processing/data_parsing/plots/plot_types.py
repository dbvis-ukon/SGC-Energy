from typing import TypedDict, Optional

from shapely.geometry.base import BaseGeometry


class Base2DGeometryType(TypedDict):
    id: int
    geometry: BaseGeometry


class DistrictAreaUse(Base2DGeometryType):
    alkis_id: str  # "oid" in original data
    name: Optional[str]  # optional name if it's a significant / named part of town
    last_update: Optional[str]  # "aktualit" in original data
    area_use: str  # "nutzart" in original data
    description: Optional[str]  # "bez" in original data


class PlotData(Base2DGeometryType):
    plot_identifier: str  # "flstkennz" in original data
    short_id: str  # "flurstnr" in original data
    name: Optional[str]  # optional name if it's a significant / named part of town
    area_use: str  # "nutzart" in original data
    description: Optional[str]  # "bez" in original data
    plot_area: float  # "flaeche" in original data


class BuildingData(Base2DGeometryType):
    alkis_id: str  # "oid" in original data
    name: Optional[str]  # optional name if it's a significant / named part of town
    building_use: Optional[str]  # "funktion" in original data
    description: Optional[str]  # "gebnutzbez" in original data
    raw_address: Optional[str]  # "lagebeztxt" in original data
    ground_area: float
    is_housing: bool
