import React, {createContext, useContext, useMemo } from "react";
import {Layer, MapViewState} from "@deck.gl/core";
import {getTileLayer} from "./layer-builder/tile-layer.ts";
import {getMapViewProperties} from "../../base-map-vis/base-map-helper.ts";



export interface ILayerContext {
    layers: Layer[],
    initViewState: MapViewState,
    applyViewStateConstraints: (viewState: MapViewState) => MapViewState,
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


    const { initViewState, applyViewStateConstraints } = useMemo(
        () => getMapViewProperties(),
        [] // only compute once
    );

    const tileLayerMemo = useMemo(
        () => getTileLayer(initViewState)
        , []);

    const layers: Layer[] = useMemo(() => {
        return [
            tileLayerMemo,

        ].filter(Boolean) as Layer[];

    }, [
        tileLayerMemo,

    ]);

    // Provide the context value
    const contextValue: ILayerContext = {
        layers,
        initViewState,
        applyViewStateConstraints
    };

    return (
        <LayerManagerContext value={contextValue}>
            {children}
        </LayerManagerContext>
    );
};


