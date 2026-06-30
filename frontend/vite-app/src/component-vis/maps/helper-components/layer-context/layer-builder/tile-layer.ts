import {TileLayer} from "@deck.gl/geo-layers";
import {BitmapLayer} from "@deck.gl/layers";
import {MapViewState} from "@deck.gl/core";


export const getTileLayer = (initViewState: MapViewState) => {
    return new TileLayer({
        id: 'minimal-streets',
        data: 'https://cartodb-basemaps-a.global.ssl.fastly.net/light_nolabels/{z}/{x}/{y}.png',
        minZoom: initViewState.minZoom,
        maxZoom: Math.min(20, initViewState.maxZoom ?? 24), // fine tune so the tile layer is not to zoomed in
        tileSize: 256,
        renderSubLayers: props => {
            const {boundingBox} = props.tile;
            return new BitmapLayer(props, {
                data: undefined,
                image: props.data,
                bounds: [boundingBox[0][0], boundingBox[0][1], boundingBox[1][0], boundingBox[1][1]]
            });
        },
    });
}