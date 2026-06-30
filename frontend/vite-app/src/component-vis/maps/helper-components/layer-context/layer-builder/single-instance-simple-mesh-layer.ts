import {
    MapSimpleMeshData,
} from "../../../base-map-vis/map-feature-types.ts";
import {SimpleMeshLayer} from "@deck.gl/mesh-layers";
import {COORDINATE_SYSTEM} from "@deck.gl/core";
import {CullMode} from "@luma.gl/core";


type SingleInstanceMeshLayerOpts = {
    meshData: MapSimpleMeshData
    layerId: string;
    cullMode?: CullMode;
};

const getSingleInstanceSimpleMeshLayer = ({
                                              meshData,
                                              layerId,
                                              cullMode = "front",
                         }: SingleInstanceMeshLayerOpts): SimpleMeshLayer<MapSimpleMeshData> => {

    return new SimpleMeshLayer<MapSimpleMeshData>({
        id: layerId,
        data: [null], // no need for multiple instances, we just take our singular mesh and render it!
        // Docu is wrong and the desired type isn't exposed, but we use our custom types mirroring the structure
        mesh: meshData.combinedMesh,
        getPosition: meshData.combinedPosition,
        getColor: meshData.color,
        coordinateSystem: COORDINATE_SYSTEM.LNGLAT,
        pickable: false,
        parameters: {
            cullMode
        }
    });
}

export default getSingleInstanceSimpleMeshLayer
