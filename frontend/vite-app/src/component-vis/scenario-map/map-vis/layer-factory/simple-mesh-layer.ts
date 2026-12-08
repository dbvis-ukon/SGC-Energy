import {SimpleMeshLayer} from "@deck.gl/mesh-layers";
import {CullMode} from "@luma.gl/core";
import {MapInstancedMeshData, MapInstancedMeshFeatureType} from "../../base-map-vis/map-feature-types.ts";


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
        getPosition: (d: MapInstancedMeshFeatureType) => d.position,
        getOrientation: (d: MapInstancedMeshFeatureType) => (d.orientation ? d.orientation : [0, 0, 0]),
        getColor: (d: MapInstancedMeshFeatureType) => d.color,
        coordinateSystem: 'lnglat',
        pickable: false,
        parameters: {
            cullMode
        }
    });
}

export default getSimpleMeshLayer
