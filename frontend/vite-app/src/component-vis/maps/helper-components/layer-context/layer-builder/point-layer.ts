import {Color} from "@deck.gl/core";
import {ScatterplotLayer} from '@deck.gl/layers';
import {MapPointFeatureType} from "../../../base-map-vis/map-feature-types.ts";
import {IdClickHandler, IdHoverHandler, IsHighlighted} from "../../../old-interaction-context/interaction-types.ts";


type PointLayerOpts = {
    pointFeatures: MapPointFeatureType[]
    layerId: string;
    isHighlighted: IsHighlighted;
    highlightColor: Color;
    triggerKey: string;
    onHoverId: IdHoverHandler;
    onClickId: IdClickHandler;
};

const getPointLayer = ({
                           pointFeatures,
                           layerId,
                           isHighlighted,
                           highlightColor,
                           triggerKey,
                           onHoverId,
                           onClickId,
                       }: PointLayerOpts
): ScatterplotLayer<MapPointFeatureType> => {

    return new ScatterplotLayer<MapPointFeatureType>({
        id: layerId,
        data: pointFeatures,
        getPosition: (d: MapPointFeatureType) => d.geometry,
        getFillColor: (d: MapPointFeatureType) => (isHighlighted(layerId, d.id) ? highlightColor : d.color),
        getLineColor: (d: MapPointFeatureType) => ((isHighlighted(layerId, d.id) ? [255, 255, 255] : [0, 0, 0]) as Color),
        getLineWidth: 2,
        getRadius: (d: MapPointFeatureType) => d.radius,
        stroked: true,
        filled: true,
        radiusUnits: 'pixels',
        lineWidthUnits: 'pixels', // make stroke width in pixels so it stays consistent
        updateTriggers: {
            getFillColor: triggerKey,
            getRadius: triggerKey
        },
        pickable: true,
        autoHighlight: false, // we do our own custom highlighting
        onHover: (info) => {
            const id: string = info?.object?.id ?? null;
            onHoverId(layerId, id, info);
        },
        onClick: (info) => {
            const id = info?.object?.id;
            if (id) onClickId(layerId, id, info);
        }
    });
}

export default getPointLayer;