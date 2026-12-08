import {ScatterplotLayer} from '@deck.gl/layers';
import {MapPointFeatureType} from "../../base-map-vis/map-feature-types.ts";
import {PointStyle} from "../style-helper/map-style-types.ts";
import {layerInteraction} from "../style-helper/map-interaction-types.ts";
import {IdHoverHandler} from "../../contexts/interaction/interaction-types.ts";


type PointLayerOpts = {
    pointFeatures: MapPointFeatureType[]
    layerId: string;
    style: PointStyle;
    interaction?: layerInteraction;
    onHoverId?: IdHoverHandler;
};

const getPointLayer = (
    {
        pointFeatures,
        layerId,
        style,
        interaction,
        onHoverId,
    }: PointLayerOpts
): ScatterplotLayer<MapPointFeatureType> => {


    const {fillColorForId, lineColorForId, lineWidthForId, radiusForId, flags, styleKey} = style;
    const {filled, stroked, radiusUnits, lineWidthUnits} = flags;

    return new ScatterplotLayer<MapPointFeatureType>({
        id: layerId,
        data: pointFeatures,

        getPosition: (d: MapPointFeatureType) => d.geometry,
        getFillColor: (d: MapPointFeatureType) => fillColorForId(d.id),
        getLineColor: (d: MapPointFeatureType) => lineColorForId(d.id),
        getLineWidth: (d: MapPointFeatureType) => lineWidthForId(d.id),
        getRadius: (d: MapPointFeatureType) => radiusForId(d.id),

        filled,
        stroked,
        radiusUnits,
        lineWidthUnits,

        // Render Params
        parameters: {
            depthCompare: 'always',
            depthWriteEnabled: false,
        },

        updateTriggers: {
            getFillColor: styleKey,
            getLineColor: styleKey,
            getLineWidth: styleKey,
            getRadius: styleKey,
        },
        pickable: interaction?.pickable ?? false,
        autoHighlight: false, // we do our own custom highlighting
        onHover: onHoverId ? info => {
            onHoverId(layerId, info?.object?.id ?? null, info)
        } : undefined,
        onClick: interaction?.onClickId
            ? info => {
                const id = info?.object?.id;
                if (id) interaction.onClickId!(layerId, id, info);
            }
            : undefined,
    });
}

export default getPointLayer;