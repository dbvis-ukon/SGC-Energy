from typing import TypedDict, NewType, Optional, Literal, TypeAlias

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

AddressSource = Literal["lod2", "alkis", "plot", "none"]


class CleanAddress(TypedDict):
    street: Optional[str]
    number: int  # can be -1 if no valid number is given
    addendum: Optional[str]
    source: AddressSource


class PvPotentialBaseData(TypedDict):
    roof_segment_id: int  # -1 = no roof plane detected (no data)
    common_building_id: int  # useful later for matching it to our building data

    # Specific Data
    roof_type: str  # 'Flachdach' | 'Spitzdach'
    roof_tilt_deg: float  # Neigung, -1 = undefined (NaN after cleaning)
    roof_azimuth_deg: float  # Ausrichtung, 180 = South, -1 = undefined (NaN after cleaning)

    roof_area_2d_m2: float  # footprint area
    roof_area_3d_m2: float  # sloped surface area

    pv_is_rack_mounted: int  # Aufständerung, 1 = tilted racks
    pv_suitability_class: int  # Eignung PV, 1 = best, 6 = unsuitable, 8 = no data
    solar_thermal_suitability_class: int  # Eignung Solarthermie, same scale

    usable_area_pv_flush_m2: float  # ≈ 5 m² per kWp
    usable_area_pv_racked_m2: float  # ≈ 9.5 m² per kWp
    usable_area_solar_thermal_m2: float

    irradiation_kwh_per_m2_per_year: float  # Einstrahlung, 0 on no-data rows (NaN after cleaning)
    shading_loss_flush_pct: float  # Verschattung
    shading_loss_racked_pct: float  # Verschattung aufgeständert

    relative_yield_flush_pct: float  # % of best possible (≈ 1115 kWh/kWp)
    relative_yield_racked_pct: float
    energy_yield_per_kwp_flush_kwh_per_kwp_per_year: float
    energy_yield_per_kwp_racked_kwh_per_kwp_per_year: float
    energy_yield_total_flush_kwh_per_year: float
    energy_yield_total_racked_kwh_per_year: float

    installable_peak_power_kwp: float
    energy_yield_chosen_kwh_per_year: float  # main result column
    module_count: int  # 440 Wp modules
    co2_savings_kg_per_year: float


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
    coordinates: list[list[Coord2D]]


class Base3DGeometryType(TypedDict):
    geometry: GeoJSONGeometry  # 2D ground level
    anchor: Coord3D  # global anchor copied for all
    grouped_mesh: SurfaceMeshCollection  # grouped meshes for this building (all parts)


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


FrontSource = Literal["street", "largest_wall"]


class BuildingFrontData(TypedDict):
    azimuth: float  # outward normal of the front facade, degrees from north
    width: float  # footprint extent along the front [m]
    neighbor_left: bool  # seen from the street
    neighbor_right: bool
    neighbor_front: bool
    neighbor_back: bool
    source: FrontSource
    street_distance: Optional[float]  # footprint to address street [m], None without match


class CleanBuildingData(TypedDict):
    id: int
    meta: BuildingMetaData
    model: Base3DGeometryType  # used for rendering
    surfaces: BuildingSurfaceAreas  # used for further calculations
    volume: BuildingVolumeData
    solar: list[PvPotentialBaseData]
    front: Optional[BuildingFrontData]


class PlotMetaData(TypedDict):
    plot_id: str
    short_id: str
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


########################################################################################################################
# Simple Street Network Types

class SimpleStreetNode(TypedDict):
    node_id: int
    coord: Coord2D
    degree: int


class SimpleStreetEdge(TypedDict):
    edge_id: int
    node_ids: tuple[int, int]
    type: str


type BuildingToStreetNodeLookup = dict[int, int]  # clean_building_id -> node_id


class BackendSimpleStreetPayload(TypedDict):
    nodes: list[SimpleStreetNode]
    edges: list[SimpleStreetEdge]
    map: BuildingToStreetNodeLookup


########################################################################################################################
# TABULA Building Types

# Envelope measure spec, mirrored from backend (ENVELOPE_MEASURES keys)
MeasureSpec = Literal[
    "rafter_and_extra_layer", "i_joists", "warm_roof", "warm_roof_replace",
    "accessible", "nonaccessible", "accessible_replace",
    "etics", "etics_replace", "cavity_fill", "interior",
    "top_screed", "top_floorboards", "below", "below_clad",
    "2wsv", "3wsv", "ph",
    "insulated", "insulated_ph",
]

# TABULA construction border, lowercased; mirrored from backend
Border = Literal["ext", "unh", "cellar", "soil"]


class BackendTabulaBuildingData(TypedDict):
    id: int

    # Identification
    country_code: str
    data_type_code: str
    building_variant_code: str
    building_variant_number: int  # 1 = original state, 2 = usual, 3 = advanced refurbishment
    iwu_size: str  # SFH | TH | MFH | AB
    construction_year_class_code: str
    construction_year_first: int
    iwu_age: str  # A - L, derived from construction_year_class_code

    # Classification codes
    roof_type: Optional[str]
    infiltration_actual: Optional[str]
    code_roof_1: Optional[str]  # construction code, e.g. DE.Roof.ReEx.01.02
    code_roof_2: Optional[str]  # construction code, e.g. DE.Ceiling.ReEx.01.01
    code_wall_1: Optional[str]
    code_wall_2: Optional[str]
    code_wall_3: Optional[str]
    code_floor_1: Optional[str]
    code_floor_2: Optional[str]
    construction_border_roof_1: Optional[Border]
    construction_border_roof_2: Optional[Border]
    construction_border_wall_1: Optional[Border]
    construction_border_wall_2: Optional[Border]
    construction_border_wall_3: Optional[Border]
    construction_border_floor_1: Optional[Border]
    construction_border_floor_2: Optional[Border]
    attic_cond: Optional[str]  # - | N | P | C | NI | PI
    cellar_cond: Optional[str]  # - | N | P | C | NI | PI

    # General geometry
    v_c: Optional[float]
    v_estim_c: Optional[float]
    a_c_living: Optional[float]
    n_apartment: Optional[float]
    n_storey: Optional[float]
    h_room: Optional[float]

    # Thermal bridging
    delta_u_thermal_bridging_original: Optional[float]
    delta_u_thermal_bridging_refurbished: Optional[float]

    # Envelope areas
    a_calc_roof_1: Optional[float]
    a_calc_roof_2: Optional[float]
    a_calc_wall_1: Optional[float]
    a_calc_wall_2: Optional[float]
    a_calc_wall_3: Optional[float]
    a_calc_floor_1: Optional[float]
    a_calc_floor_2: Optional[float]
    a_calc_window_1: Optional[float]
    a_calc_window_2: Optional[float]
    a_calc_door_1: Optional[float]
    a_calc_window_horizontal: Optional[float]
    a_calc_window_east: Optional[float]
    a_calc_window_south: Optional[float]
    a_calc_window_west: Optional[float]
    a_calc_window_north: Optional[float]

    # Original U-values
    u_roof_1: Optional[float]
    u_roof_2: Optional[float]
    u_wall_1: Optional[float]
    u_wall_2: Optional[float]
    u_wall_3: Optional[float]
    u_floor_1: Optional[float]
    u_floor_2: Optional[float]
    u_window_1: Optional[float]
    u_window_2: Optional[float]
    u_door_1: Optional[float]

    # Original g-values
    g_gl_n_window_1: Optional[float]
    g_gl_n_window_2: Optional[float]

    # Existing insulation thickness, display only
    d_insulation_roof_1: Optional[float]
    d_insulation_roof_2: Optional[float]
    d_insulation_wall_1: Optional[float]
    d_insulation_wall_2: Optional[float]
    d_insulation_wall_3: Optional[float]
    d_insulation_floor_1: Optional[float]
    d_insulation_floor_2: Optional[float]

    # Existing resistance incl. R_add (= 1 / U_Actual of V1)
    r_before_roof_1: Optional[float]
    r_before_roof_2: Optional[float]
    r_before_wall_1: Optional[float]
    r_before_wall_2: Optional[float]
    r_before_wall_3: Optional[float]
    r_before_floor_1: Optional[float]
    r_before_floor_2: Optional[float]

    # Additional resistance of bordering unheated space
    r_add_unheated_space_roof_1: Optional[float]
    r_add_unheated_space_roof_2: Optional[float]
    r_add_unheated_space_wall_1: Optional[float]
    r_add_unheated_space_wall_2: Optional[float]
    r_add_unheated_space_wall_3: Optional[float]
    r_add_unheated_space_floor_1: Optional[float]
    r_add_unheated_space_floor_2: Optional[float]

    # Refurbishment insulation thickness
    d_insulation_measure_roof_1: Optional[float]
    d_insulation_measure_roof_2: Optional[float]
    d_insulation_measure_wall_1: Optional[float]
    d_insulation_measure_wall_2: Optional[float]
    d_insulation_measure_wall_3: Optional[float]
    d_insulation_measure_floor_1: Optional[float]
    d_insulation_measure_floor_2: Optional[float]

    # Refurbishment measure codes, e.g. DE.Wall.Insulation12cm.01
    code_measure_roof_1: Optional[str]
    code_measure_roof_2: Optional[str]
    code_measure_wall_1: Optional[str]
    code_measure_wall_2: Optional[str]
    code_measure_wall_3: Optional[str]
    code_measure_floor_1: Optional[str]
    code_measure_floor_2: Optional[str]

    # Refurbishment measure types: Add | Replace
    measure_type_roof_1: Optional[str]
    measure_type_roof_2: Optional[str]
    measure_type_wall_1: Optional[str]
    measure_type_wall_2: Optional[str]
    measure_type_wall_3: Optional[str]
    measure_type_floor_1: Optional[str]
    measure_type_floor_2: Optional[str]

    # Opening measure codes, e.g. DE.Window.2p-LowE-arg.01
    code_measure_window_1: Optional[str]
    code_measure_window_2: Optional[str]
    code_measure_door_1: Optional[str]

    # Standard measure spec of V2/V3, key of ENVELOPE_MEASURES
    measure_roof_1: Optional[MeasureSpec]
    measure_roof_2: Optional[MeasureSpec]
    measure_wall_1: Optional[MeasureSpec]
    measure_wall_2: Optional[MeasureSpec]
    measure_wall_3: Optional[MeasureSpec]
    measure_floor_1: Optional[MeasureSpec]
    measure_floor_2: Optional[MeasureSpec]
    measure_window_1: Optional[MeasureSpec]
    measure_window_2: Optional[MeasureSpec]
    measure_door_1: Optional[MeasureSpec]

    # Refurbishment g-values
    g_gl_n_measure_window_1: Optional[float]
    g_gl_n_measure_window_2: Optional[float]

    # Actual U-values of the variant
    u_actual_roof_1: Optional[float]
    u_actual_roof_2: Optional[float]
    u_actual_wall_1: Optional[float]
    u_actual_wall_2: Optional[float]
    u_actual_wall_3: Optional[float]
    u_actual_floor_1: Optional[float]
    u_actual_floor_2: Optional[float]
    u_actual_window_1: Optional[float]
    u_actual_window_2: Optional[float]
    u_actual_door_1: Optional[float]

    # Original state from V1 without R_add, u_existing = 1 / (r_0 + r_removable)
    u_existing_roof_1: Optional[float]
    u_existing_roof_2: Optional[float]
    u_existing_wall_1: Optional[float]
    u_existing_wall_2: Optional[float]
    u_existing_wall_3: Optional[float]
    u_existing_floor_1: Optional[float]
    u_existing_floor_2: Optional[float]

    # Bare construction incl. R_si + R_se, kept by every measure [m²K/W]
    r_0_roof_1: Optional[float]
    r_0_roof_2: Optional[float]
    r_0_wall_1: Optional[float]
    r_0_wall_2: Optional[float]
    r_0_wall_3: Optional[float]
    r_0_floor_1: Optional[float]
    r_0_floor_2: Optional[float]

    # Existing layers beyond r_0 (old insulation, infill, air gap), removed by Replace
    r_removable_roof_1: Optional[float]
    r_removable_roof_2: Optional[float]
    r_removable_wall_1: Optional[float]
    r_removable_wall_2: Optional[float]
    r_removable_wall_3: Optional[float]
    r_removable_floor_1: Optional[float]
    r_removable_floor_2: Optional[float]


class BackendTabulaPayload(TypedDict):
    buildings: list[BackendTabulaBuildingData]
