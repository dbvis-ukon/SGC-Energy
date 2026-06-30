import {CustomMeshType, MapSimpleMeshData} from "../../component-vis/maps/base-map-vis/map-feature-types.ts";
import {BaseDisplayText} from "../../component-vis/maps/old-interaction-context/interaction-types.ts";
import {Building3dModelDataBackendType, SurfaceKind, surfaceKinds} from "../../api-handler/backend-data-types.ts";
import {Color} from "@deck.gl/core";


export type Building3DModelData = {
    building3DMeshData: Record<SurfaceKind, MapSimpleMeshData>;
    building3DMetaData: Map<string, BaseDisplayText[]>;
};


type MeshAccumulator = {
    positions: number[];
    indices: number[];
};

export const formatCustomMesh = (
    positions: number[],
    triangleIndices: number[]
): CustomMeshType => {
    return {
        attributes: {
            POSITION: {
                value: new Float32Array(positions.flat()),
                size: 3
            }
        },
        indices: {
            value: new Uint32Array(triangleIndices),
            size: 3
        }
    };
}



export function build3DModelData(
    raw3DModels: Building3dModelDataBackendType
): Building3DModelData {

    const {building_models} = raw3DModels;
    const surfaceColors = new Map<SurfaceKind, Color>([
        ["ground", [255, 127, 0]],
        ["wall",   [220, 220, 220]],
        ["roof",   [200, 0, 0]],
    ]);


    const surfaceAccumulators: Record<SurfaceKind, MeshAccumulator> = {
        roof:   { positions: [], indices: [] },
        wall:   { positions: [], indices: [] },
        ground: { positions: [], indices: [] },
    };


    const building3DMeshData: Record<SurfaceKind, MapSimpleMeshData> = {} as Record<SurfaceKind, MapSimpleMeshData>;
    const building3DMetaData = new Map<string, BaseDisplayText[]>();

    let global_anchor = building_models[0].building_geometry[0].anchor; // all the same we just take the first

    for (const buildingModel of building_models) {
        for (const buildingGeometry of buildingModel.building_geometry) {

            for (const surfaceKind of surfaceKinds) {
                const mesh = buildingGeometry.grouped_mesh[surfaceKind];
                if (!mesh) continue;

                const acc = surfaceAccumulators[surfaceKind];

                const vertexOffset = acc.positions.length / 3;

                // append positions
                acc.positions.push(...mesh.positions);

                // append indices with offset
                for (const i of mesh.indices) {
                    acc.indices.push(i + vertexOffset);
                }
            }
        }
    }

    for (const surfaceKind of surfaceKinds) {
        const { positions, indices } = surfaceAccumulators[surfaceKind];

        if (positions.length === 0) continue;

        const combinedMesh: CustomMeshType =
            formatCustomMesh(positions, indices);

        building3DMeshData[surfaceKind] = {
            kind: "simple-mesh",
            combinedMesh,
            combinedPosition: global_anchor,
            color: surfaceColors.get(surfaceKind) ?? [0, 0, 0],
        }
    }


    //let cubeVertexOffset = 0;
    // const cube1 = makeCube([0, 0, 0]);
    //
    // positions.push(...cube1.positions);
    // indices.push(...cube1.indices.map(i => i + cubeVertexOffset));
    // cubeVertexOffset += cube1.positions.length / 3;
    // const combinedCubeMesh: CustomMeshType = getCustomMesh(positions, indices);



    return { building3DMeshData, building3DMetaData };
}
