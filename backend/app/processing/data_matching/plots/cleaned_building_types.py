from typing import Optional, TypedDict

from shapely.geometry.base import BaseGeometry

from app.processing.data_parsing.building_model.building_model_types import Base3DGeometryType


class CleanAddress(TypedDict):
    street: Optional[str]
    number: int  # can be -1 if no valid number is given
    addendum: Optional[str]


class BuildingVolumeData(TypedDict):
    box_volume: float  # volume of the base rectangular block
    roof_volume: float  # volume of the roof shape (0 if flat)
    box_height: float  # height of the base block (ground to eave)
    roof_height: float  # vertical rise of the roof (0 if flat)
    total_height: float  # ground to ridge/apex


class BuildingMetaData(TypedDict):
    old_id: str
    use: str
    address: CleanAddress
    is_protected: bool  # base case false
    build_year: int  # can be -1
    name: Optional[str]
    descr: Optional[str]
    living_area: Optional[float]
    floors: int
    iwu_type: str
    iwu_age_class: str


class OrientedSurfaceArea(TypedDict):
    area: float
    orientation: float  # degrees from north (Azimuth) [0°, 360°]
    inclination: float  # degrees from horizontal (Slope, Pitch) [0°, 90°]


class BuildingSurfaceAreas(TypedDict):
    base_area: float
    wall_area: list[OrientedSurfaceArea]
    roof_area: list[OrientedSurfaceArea]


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
    model: BaseGeometry  # used for rendering
    house_buildings: list[int]
    auxiliary_buildings: list[int]
