import React, {createContext, useContext, useMemo} from "react";
import {Layer,} from "@deck.gl/core";


import {useClusterLayerBuilder} from "./data-layer-builder/cluster-layer/cluster-builder.ts";
import {useBaseTileLayerBuilder} from "./data-layer-builder/BaseTileLayer.ts";
import {useBuildingLayerBuilder} from "./data-layer-builder/building-layer/building-builder.ts";
import {useNetworkLayerBuilder} from "./data-layer-builder/network-layer/network-builder.ts";
import {useQuarterLayerBuilder} from "./data-layer-builder/quarter-layer/quarter-builder.ts";


export interface ILayerContext {
    layers: Layer[],
}


const LayerManagerContext = createContext<ILayerContext | undefined>(undefined);

export const useLayerContext = () => {
    const context = useContext(LayerManagerContext);
    if (!context) {
        throw new Error('useLayer must be used within a LayerProvider');
    }
    return context;
};

export const LayerProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {


    const tileLayer = useBaseTileLayerBuilder()
    const quarterOutlineLayer = useQuarterLayerBuilder() // quarter overview only
    const clusterPolygonLayer = useClusterLayerBuilder()
    const {
        buildingPolygonLayer,
        buildingExtrusionLayer,
        Building_3D_Model_Roof_Layer,
        Building_3D_Model_Wall_Layer,
        Building_3D_Model_Roof_Wire_Layer,
        Building_3D_Model_Wall_Wire_Layer
    } = useBuildingLayerBuilder()

    const {nodeLayer, edgeLayer} = useNetworkLayerBuilder()


    const layers: Layer[] = useMemo(() => {
        return [
            tileLayer,
            quarterOutlineLayer,
            edgeLayer, nodeLayer,
            clusterPolygonLayer,
            buildingPolygonLayer,
            buildingExtrusionLayer,
            Building_3D_Model_Roof_Layer,
            Building_3D_Model_Wall_Layer,
            Building_3D_Model_Roof_Wire_Layer,
            Building_3D_Model_Wall_Wire_Layer
        ].filter(Boolean) as Layer[];
    }, [tileLayer, quarterOutlineLayer, clusterPolygonLayer,
        nodeLayer, edgeLayer,
        buildingPolygonLayer, buildingExtrusionLayer,
        Building_3D_Model_Roof_Layer, Building_3D_Model_Wall_Layer,
        Building_3D_Model_Roof_Wire_Layer, Building_3D_Model_Wall_Wire_Layer]);

    // Provide the context value
    const contextValue: ILayerContext = {
        layers,
    };

    return (
        <LayerManagerContext value={contextValue}>
            {children}
        </LayerManagerContext>
    );
};

