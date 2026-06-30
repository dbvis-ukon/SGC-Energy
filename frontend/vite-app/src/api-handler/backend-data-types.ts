import {Coord, Coord3D, PolygonCoords} from "../component-vis/maps/base-map-vis/map-feature-types.ts";


// API result types:
export interface BaseBackendPolygonGeometry {
    coordinates: PolygonCoords,
    type: string;
}

export interface BaseBackendPolygonGeometryType {
    id: number;
    geometry: BaseBackendPolygonGeometry
}

export interface DistrictAreaUseBackendType extends BaseBackendPolygonGeometryType {
    old_identifier: string;
    name?: string;
    last_update?: string;
    area_use: string;
    description?: string;
}

export interface AreaUseDataResponse {
    area_usage: DistrictAreaUseBackendType[];
}

export interface PlotDataBackendType extends BaseBackendPolygonGeometryType {
    old_identifier: string;
    plot_identifier: string;
    name?: string;
    area_use: string;
    description?: string;
    plot_area?: number;
}

export interface PlotDataResponse {
    plots: PlotDataBackendType[];
}

export interface BuildingDataBackendType extends BaseBackendPolygonGeometryType {
    old_identifier: string;
    name: string;
    building_use: string;
    description?: string;
    raw_address: string;
    plot_area: number;
    is_housing: boolean;
}

export interface BuildingDataResponse {
    buildings: BuildingDataBackendType[];
}

export interface TriMesh {
    positions: number[]  // flat [x,y,z,...] in *local* coords (pos - anchor), always divisible by 3
    indices: number[]  // uint32 indices into vertex list (triangles), always divisible by 3
    normals: number[]  // optional, same length as positions
}

export const surfaceKinds = ["roof", "wall", "ground"] as const;
export type SurfaceKind = typeof surfaceKinds[number];

export type SurfaceMeshCollection = Record<SurfaceKind, TriMesh>;

export interface Base3DGeometryType {
    geometry: BaseBackendPolygonGeometry  // 2D ground level
    anchor: Coord3D  // for the meshes, so they only store relative/localized distances
    grouped_mesh: SurfaceMeshCollection  // grouped mesh for this building (all parts)
}

export interface Building3dModelDataFeatureType {
    id: number;
    old_identifier: string;
    raw_address: string;
    building_geometry: Base3DGeometryType[]
}

export interface Building3dModelDataBackendType {
    building_models: Building3dModelDataFeatureType[];
}

export interface Building3dModelDataResponse {
    building_3d_models: Building3dModelDataBackendType;
}

export interface RawGridNode {
    name: string;
    node_id: number;
    coord: [number, number]; // a single coordinate
    sub_net_id: number;
    type: string;
}

export interface RawGridEdge {
    cable_type: number;
    edge_id: number;
    node_ids: [number, number]; // tuple of 2 node IDs
    occurrence: number;
    sub_net_id: number;
}

export interface GridDataBackendType {
    nodes: RawGridNode[];
    edges: RawGridEdge[];
}

export interface GridDataResponse extends GridDataBackendType {}













export interface RawHousePolygons {
    index: number;
    name: string | null;
    geometry: [number, number][][]; // coordinate arrays, with the first being the outer shell the rest being holes
    raw_address: string;
    unique_building_id: string;
    unique_plot_id: string;
    address_street: string;
    address_number: string | null;
    address_addendum: string;
    build_area: number;
    building_description: string;
    building_use: string;
}

export interface RawOSMNode{
    id: number;
    geometry: [number, number][]; // a single coordinate, not an array of coords bit it's still wrapped
    is_junction: boolean;
}

export interface RawOSMEdge extends RawGridEdge {}


export interface AbstractNode {
    node_id: number;
    name: string;
    coord: Coord;
}

export interface AbstractEdge {
    edge_id: number;
    node_ids: [number, number];
}


export interface AbstractNodeVariants {
    base: AbstractNode[];
    left: AbstractNode[];
    right: AbstractNode[];
}

export interface AbstractEdgeVariants {
    base: AbstractEdge[];
    left: AbstractEdge[];
    right: AbstractEdge[];
}

export interface ClusterToAbstractEdge {
    [cluster_id: number]: number[]; // edge ids
} // due to how json is converted the key will probably be string!

export interface AbstractEdgeToCluster {
    [edge_id: number]: number[]; // cluster ids
} // due to how json is converted the key will probably be string!

export interface ClusterToHouses {
    [cluster_id: number]: string[]; // building/ house ids
}

export interface HouseToCluster {
    [unique_building_id: string]: number; // cluster id (unique for each house)
}







export interface OSMStreetsResponse {
    osm_points: {[id: string]: RawOSMNode};
    osm_edges: RawOSMEdge[];
}

export interface AbstractClusteredNetworkResponse {
    nodes: AbstractNodeVariants;
    edges: AbstractEdgeVariants;
    cluster_to_edges: ClusterToAbstractEdge;
    edge_to_clusters: AbstractEdgeToCluster;
    cluster_to_houses: ClusterToHouses;
    house_to_clusters: HouseToCluster;
}


