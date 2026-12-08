import {SimpleMeshLayer} from "@deck.gl/mesh-layers";
import {CullMode} from "@luma.gl/core";
import {MapSimpleMeshData} from "../../base-map-vis/map-feature-types.ts";


type SingleInstanceMeshLayerOpts = {
    meshData: MapSimpleMeshData
    layerId: string;
    cullMode?: CullMode;
    depthWrite?: boolean;
    wireframe?: boolean;
};

const getSingleInstanceSimpleMeshLayer = (
    {
        meshData,
        layerId,
        cullMode = "none",
        depthWrite = true,
        wireframe = false,
    }: SingleInstanceMeshLayerOpts): SimpleMeshLayer<MapSimpleMeshData> => {

    return new SimpleMeshLayer<MapSimpleMeshData>({
        id: layerId,
        data: [null], // no need for multiple instances, we just take our singular mesh and render it!
        // Doc is wrong and the desired type isn't exposed, but we use our custom types mirroring the structure
        mesh: meshData.combinedMesh,
        getPosition: meshData.combinedPosition,
        getColor: meshData.color,
        coordinateSystem: 'lnglat',
        pickable: false, // this only creates headaches with the hitboxes not properly aligned
        parameters: {
            cullMode,
            depthWriteEnabled: depthWrite,
        },
        material: {
            ambient: 0.9, diffuse: 0.2, shininess: 0, specularColor: [0, 0, 0]
        },
        wireframe,
    });
}

export default getSingleInstanceSimpleMeshLayer
