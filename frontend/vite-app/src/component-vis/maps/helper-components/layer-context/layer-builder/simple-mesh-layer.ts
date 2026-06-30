import {
    MapInstancedMeshData,
    MapInstancedMeshFeatureType,
} from "../../../base-map-vis/map-feature-types.ts";
import {SimpleMeshLayer} from "@deck.gl/mesh-layers";
import {COORDINATE_SYSTEM} from "@deck.gl/core";
import {CullMode} from "@luma.gl/core";


type MeshLayerOpts = {
    meshData: MapInstancedMeshData
    layerId: string;
    cullMode?: CullMode;
};


const getSimpleMeshLayer = ({
                                meshData,
                                layerId,
                                cullMode = "front",
                         }: MeshLayerOpts): SimpleMeshLayer<MapInstancedMeshFeatureType> => {


    return new SimpleMeshLayer<MapInstancedMeshFeatureType>({
        id: layerId,
        data: meshData.features,
        mesh: meshData.mesh,
        getPosition: (d: MapInstancedMeshFeatureType)=> d.position,
        getOrientation: (d: MapInstancedMeshFeatureType) => (d.orientation ? d.orientation : [0,0,0]),
        getColor: (d: MapInstancedMeshFeatureType)=> d.color,
        coordinateSystem: COORDINATE_SYSTEM.LNGLAT,
        pickable: false,
        parameters: {
            cullMode
        }
    });
}

export default getSimpleMeshLayer
