from typing import Literal, Optional, TypedDict

from shapely.geometry.base import BaseGeometry

from app.processing.data_parsing.building_model.building_model_types import Surface3DGeometryType
from app.processing.data_parsing.photovoltaic_potential.pv_data_types import PvPotentialBaseData


# helper types:
class CombinedSolarRoofData(TypedDict):
    common_building_id: int
    roof_ids: list[int]
    geometry: BaseGeometry


# final types
AddressSource = Literal["lod2", "alkis", "plot", "none"]


class CleanAddress(TypedDict):
    street: str
    number: int  # can be -1 if no valid number is given
    addendum: str
    source: AddressSource


class VolumePartData(TypedDict):
    part_id: int  # matches OrientedSurfaceArea.part_id
    base_area: float  # projected roof area of this building part
    eave_height: float  # max eave of the part's main roof faces, above ground
    roof_volume: float  # volume above eave_height within this part
    roof_type: Optional[str]  # AdV roofType code from LoD2, e.g. "1000", "3100", "5000"


class BuildingVolumeData(TypedDict):
    box_volume: float  # volume below each part's eave_height
    roof_volume: float  # volume above each part's eave_height (0 if flat)
    box_height: float  # box_volume / base area
    roof_height: float  # area-weighted ridge rise above eave_height (0 if flat)
    total_height: float  # box_height + roof_height
    parts: list[VolumePartData]


class HeatDemandReference(TypedDict):
    q_h_year: float  # space heating need [kWh/a]
    q_w_year: float  # hot water need [kWh/a]
    q_outg_year: float  # generator output heating + DHW [kWh/a]


class BuildingMetaData(TypedDict):
    alkis_id: str
    use: str
    address: CleanAddress
    name: Optional[str]
    descr: Optional[str]
    usable_floor_area: Optional[float]
    floors: int
    iwu_size: Optional[str]
    iwu_age: Optional[str]
    heritage_protected: bool  # listed building, restricts retrofit measures
    heat_demand_ref: HeatDemandReference  # provider values, info only


class OrientedSurfaceArea(TypedDict):
    part_id: int  # building part the surface belongs to
    area: float
    orientation: float  # degrees from north (Azimuth) [0°, 360°]
    inclination: float  # degrees from horizontal (Slope, Pitch) [0°, 90°]
    blocked_ratio: Optional[float]  # ratio of surface area which is blocked by other walls


class BuildingSurfaceAreas(TypedDict):
    base_area: float
    wall_area: list[OrientedSurfaceArea]
    roof_area: list[OrientedSurfaceArea]


FrontSource = Literal["street", "largest_wall"]


class PartFrontPosition(TypedDict):
    part_id: int  # matches VolumePartData.part_id
    left: float  # along the front seen from the street, 0 = left end of all parts [m]
    right: float
    front_left: float  # extent of the part's own front edge, same axis as left [m]
    front_right: float
    depth_min: float  # behind the frontmost building point [m]
    depth_max: float
    is_front: bool  # depth_min within FRONT_LINE_TOLERANCE of the building front


class BuildingFrontData(TypedDict):
    azimuth: float  # outward normal of the front facade, degrees from north
    width: float  # footprint extent along the front [m]
    neighbor_left: bool  # seen from the street
    neighbor_right: bool
    neighbor_front: bool
    neighbor_back: bool
    source: FrontSource
    street_distance: Optional[float]  # footprint to address street [m], None without match
    parts: list[PartFrontPosition]  # roof projection of each part


class CleanBuildingData(TypedDict):
    id: int
    meta: BuildingMetaData
    model: Surface3DGeometryType  # used for rendering
    surfaces: BuildingSurfaceAreas  # used for further calculations
    volume: BuildingVolumeData
    solar: list[PvPotentialBaseData]
    front: Optional[BuildingFrontData]  # set after OSM loading


class PlotMetaData(TypedDict):
    plot_id: str
    short_id: str
    use: str
    name: Optional[str]
    descr: Optional[str]


class CleanPlotData(TypedDict):
    id: int
    meta: PlotMetaData
    model: BaseGeometry  # used for rendering
    house_buildings: list[int]
    auxiliary_buildings: list[int]
