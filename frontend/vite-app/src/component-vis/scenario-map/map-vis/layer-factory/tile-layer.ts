import {TileLayer} from "@deck.gl/geo-layers";
import {BitmapLayer} from "@deck.gl/layers";
import {LayerExtension} from '@deck.gl/core';


type TileLayerProps = {
    layerId: string;
    baseUrl: string;
    minZoom?: number;
    maxZoom?: number;
    tileSize?: number;
    extensions?: LayerExtension[];
}

export const getTileLayer = (
    {
        layerId,
        baseUrl,
        minZoom,
        maxZoom,
        tileSize = 256,
        extensions = [],
    }: TileLayerProps): TileLayer => {
    return new TileLayer({
        id: layerId,
        data: baseUrl,
        minZoom: minZoom,
        maxZoom: maxZoom,
        tileSize: tileSize,
        renderSubLayers: props => {
            const {boundingBox} = props.tile;
            return new BitmapLayer(props, {
                data: undefined,
                image: props.data,
                bounds: [boundingBox[0][0], boundingBox[0][1], boundingBox[1][0], boundingBox[1][1]],
                extensions,
            });
        },
    });
}