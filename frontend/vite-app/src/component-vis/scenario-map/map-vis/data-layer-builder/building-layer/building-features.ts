import {IndexedBuildingData, SurfaceKind} from "../../../../../api-handler/backend-data-types.ts";
import {MergedBuildingLookup} from "../../../../../api-handler/optimization-data-types.ts";
import {
    CombinedMeshLookup,
    Coord3D,
    CustomMeshType,
    MapPolygonFeatureType,
    MeshAccumulator,
    PolygonCoords
} from "../../../base-map-vis/map-feature-types.ts";
import {NumberMap} from "../../style-helper/map-style-types.ts";
import {DEFAULT_COLOR_RGB} from "../../../../helper/color-helper.ts";


const formatCustomMesh = (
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


export const buildBuildingPolygonFeatures = (
    buildings: IndexedBuildingData,
    mergedBuildingLookup: MergedBuildingLookup,
): [MapPolygonFeatureType[], NumberMap, { [mergedBuildingId: string]: CombinedMeshLookup }] => {


    const buildingPolygonFeatures: MapPolygonFeatureType[] = []
    const building3DModelFeatures: { [mergedBuildingId: string]: CombinedMeshLookup } = {}
    const extrusionLookup: NumberMap = {}

    const global_anchor: Coord3D = buildings[0].model.anchor; // all the same we just take the first

    for (const [mergedBuildingId, mergedBuilding] of Object.entries(mergedBuildingLookup)) {

        //console.log(mergedBuildingId)
        const buildingHeights: number[] = []
        const surfaceAccumulators: Record<SurfaceKind, MeshAccumulator> = {
            roof: {positions: [], indices: []},
            wall: {positions: [], indices: []},
            ground: {positions: [], indices: []},
        };
        const mergedBuildingCombinedMesh: CombinedMeshLookup = {}

        // there are no mergedBuildings polygons directly, so we take the individual buildings merged together.
        for (const buildingId of mergedBuilding.ids_merged) {
            const currBuilding = buildings[buildingId];

            if (currBuilding === undefined) {
                continue;
            }

            const polygonCoords: PolygonCoords = currBuilding.model.geometry.coordinates;

            // omit the roof height so there is a continuous growing to the 3D model
            const currHeight: number = currBuilding.volume.box_height;
            buildingHeights.push(currHeight);

            buildingPolygonFeatures.push({
                id: mergedBuildingId, // this ensures all buildings of this mergedBuilding light up
                kind: "polygon",
                geometry: polygonCoords,
                color: DEFAULT_COLOR_RGB, // these will be overridden by the polygonStyles
                lineColor: DEFAULT_COLOR_RGB,
                lineWidth: 1,
                extrusionHeight: currHeight, // same as with the above color, this was just for quick testing
                // we now have polygonStyles to adapt the colors more context dependent
            })

            for (const surfaceKind of Object.keys(SurfaceKind)) {
                const mesh = currBuilding.model.grouped_mesh[surfaceKind];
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
        extrusionLookup[mergedBuildingId] = Math.max(...buildingHeights)


        for (const surfaceKind of Object.keys(SurfaceKind)) {
            const {positions, indices} = surfaceAccumulators[surfaceKind];
            if (positions.length === 0) continue;

            const combinedMesh: CustomMeshType = formatCustomMesh(positions, indices);
            mergedBuildingCombinedMesh[surfaceKind] = {
                kind: "simple-mesh",
                combinedMesh,
                combinedPosition: global_anchor,
                color: DEFAULT_COLOR_RGB,
            }
        }

        building3DModelFeatures[mergedBuildingId] = mergedBuildingCombinedMesh
    }

    return [buildingPolygonFeatures, extrusionLookup, building3DModelFeatures];
}