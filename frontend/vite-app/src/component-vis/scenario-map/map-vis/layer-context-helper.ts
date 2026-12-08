import {SurfaceKind} from "../../../api-handler/backend-data-types.ts";

export const QUARTER_OUTLINE_LAYER_ID = "QuarterOutlineLayer"
export const CLUSTER_LAYER_ID = "ClusterLayer"

export const BUILDING_LAYER_ID = "BuildingPolygonLayer"
export const BUILDING_EXTRUSION_LAYER_ID = "BuildingExtrusionLayer"
export const BUILDING_3D_MODEL_ROOF_LAYER_ID = "Building_3D_Model_Roof_Layer"
export const BUILDING_3D_MODEL_WALL_LAYER_ID = "Building_3D_Model_Wall_Layer"
export const BUILDING_3D_MODEL_ROOF_WIRE_LAYER_ID = "Building_3D_Model_Roof_Wire_Layer"
export const BUILDING_3D_MODEL_WALL_WIRE_LAYER_ID = "Building_3D_Model_Wall_Wire_Layer"

export const BUILDING_3D_MODEL_LAYER_ID_LOOKUP = {
    [SurfaceKind.roof]: [BUILDING_3D_MODEL_ROOF_LAYER_ID, BUILDING_3D_MODEL_ROOF_WIRE_LAYER_ID],
    [SurfaceKind.wall]: [BUILDING_3D_MODEL_WALL_LAYER_ID, BUILDING_3D_MODEL_WALL_WIRE_LAYER_ID],
}

export const NODE_LAYER_ID = "NodeLayer"
export const NODE_PROVIDER_LAYER_ID = "NodeProviderLayer"
export const EDGE_LAYER_ID = "EdgeLayer"

