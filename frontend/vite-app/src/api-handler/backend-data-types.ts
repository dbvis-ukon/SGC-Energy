import {Coord, Coord3D} from "../component-vis/scenario-map/base-map-vis/map-feature-types.ts";


// Nested/helper types, for internal typing refer to respective parsing step
export interface GeoJSONGeometry {
    type: string
    coordinates: Coord[][]
}

export const SurfaceKind = {
    roof: "roof",
    wall: "wall",
    ground: "ground",
}

export type SurfaceKind = (typeof SurfaceKind)[keyof typeof SurfaceKind]

export type SurfaceMeshCollection = {
    [key in SurfaceKind]: {
        positions: number[];    // flat [x,y,z,...] in *local* coords (pos - anchor)
        indices: number[];      // uint32 indices into vertex list (triangles)
        normals: number[];      // optional; same length as positions
    };
};

export interface Base3DGeometryTransportType {
    geometry: GeoJSONGeometry  // 2D ground level
    anchor: Coord3D  // for the meshes, so they only store relative/localized distances
    grouped_mesh: SurfaceMeshCollection  // grouped mesh for this building (all parts)
}

export interface PlotMetaData {
    old_id: string
    plot_id: string
    use: string
    name?: string
    descr?: string
}

export interface CleanPlotDataTransportType {
    id: number
    meta: PlotMetaData
    model: GeoJSONGeometry  // used for rendering
    house_buildings: number[]  // links to clean buildings
    auxiliary_buildings: number[]  // ^^
}


export type AddressSource = "lod2" | "alkis" | "plot" | "none"

export interface CleanAddress {
    street?: string
    number: number  // can be -1 if no valid number is given
    addendum?: string
    source: AddressSource
}


export interface HeatDemandReference {
    q_h_year: number  // space heating need [kWh/a]
    q_w_year: number  // hot water need [kWh/a]
    q_outg_year: number  // generator output heating + DHW [kWh/a]
}


export interface BuildingMetaData {
    alkis_id: string
    use: string
    address: CleanAddress
    name?: string
    descr?: string
    usable_floor_area?: number
    floors: number
    iwu_size?: string
    iwu_age?: string
    heritage_protected: boolean  // listed building, restricts retrofit measures
    heat_demand_ref: HeatDemandReference  // provider values, info only
}


export interface OrientedSurfaceArea {
    part_id?: number  // building part; absent in caches built before it existed
    area: number
    orientation: number  // degrees from north (azimuth) [0°, 360°]
    inclination: number  // degrees from horizontal (slope) [0°, 90°]
    // fraction of this surface blocked by a neighbouring wall.
    // computed by the backend's wall-proximity step, but absent from cached building
    // data generated before that step existed - always narrow before use.
    blocked_ratio?: number | null
}

export interface BuildingSurfaceAreas {
    base_area: number
    wall_area: OrientedSurfaceArea[]
    roof_area: OrientedSurfaceArea[]
}

export interface VolumePartData {
    part_id: number         // matches OrientedSurfaceArea.part_id
    base_area: number       // projected roof area of this building part
    eave_height: number     // max eave of the part's main roof faces, above ground
    roof_volume: number     // volume above eave_height within this part
    roof_type: string | null  // AdV roofType code from LoD2, e.g. "1000", "3100"
}

export interface BuildingVolumeData {
    box_volume: number   // volume below each part's eave_height
    roof_volume: number  // volume above each part's eave_height (0 if flat)
    box_height: number   // box_volume / base area
    roof_height: number  // area-weighted ridge rise above eave_height (0 if flat)
    total_height: number // box_height + roof_height
    parts: VolumePartData[]
}

export type FrontSource = "street" | "largest_wall"

// Part position in the front view, seen from the street
export interface PartFrontPosition {
    part_id: number       // matches VolumePartData.part_id
    left: number          // outer extent over full depth (m), 0 = left end of all parts
    right: number
    front_left: number    // the part's own front edge (m), same axis and origin
    front_right: number
    depth_min: number     // behind the frontmost building point (m), 0 = at front
    depth_max: number
    is_front: boolean     // part lies on the building front
}

export interface BuildingFrontData {
    azimuth: number          // outward normal of the front facade, degrees from north
    width: number            // footprint extent along the front (m)
    neighbor_left: boolean   // seen from the street
    neighbor_right: boolean
    neighbor_front: boolean
    neighbor_back: boolean
    source: FrontSource
    street_distance: number | null  // footprint to address street (m), null without match
    parts: PartFrontPosition[]
}

export interface CleanBuildingDataTransportType {
    id: number
    meta: BuildingMetaData
    model: Base3DGeometryTransportType  // used for rendering
    surfaces: BuildingSurfaceAreas  // used for further calculations
    volume: BuildingVolumeData
    front: BuildingFrontData | null  // null without unblocked walls
}


// types returned by the data routes
export interface CleanedPlotDataPayload {
    plots: CleanPlotDataTransportType[]
    buildings: CleanBuildingDataTransportType[]
}


export interface IndexedPlotData {
    [id: string]: CleanPlotDataTransportType
}

export interface IndexedBuildingData {
    [id: string]: CleanBuildingDataTransportType
}




