import {PathLayer} from '@deck.gl/layers';

import {MapPathFeatureType} from "../../base-map-vis/map-feature-types.ts";
import {IdHoverHandler} from "../../contexts/interaction/interaction-types.ts";
import {PathStyle} from "../style-helper/map-style-types.ts";
import {layerInteraction} from "../style-helper/map-interaction-types.ts";


type PathLayerOpts = {
    pathFeatures: MapPathFeatureType[]
    layerId: string;
    style: PathStyle;
    interaction?: layerInteraction;
    onHoverId?: IdHoverHandler;
};


const getPathLayer = (
    {
        pathFeatures,
        layerId,
        style,
        interaction,
        onHoverId,
    }: PathLayerOpts
): PathLayer<MapPathFeatureType> => {

    const {lineColorForId, lineWidthForId, flags, styleKey} = style;
    const { widthUnits, capRounded, jointRounded} = flags;

    return new PathLayer<MapPathFeatureType>({
        id: layerId,
        data: pathFeatures,

        getPath: (d: MapPathFeatureType) => d.geometry,
        getColor: (d: MapPathFeatureType) => lineColorForId(d.id),
        getWidth: (d: MapPathFeatureType) => lineWidthForId(d.id),

        widthUnits,
        capRounded,
        jointRounded,

        // Render params
        parameters: {
            // ground-level lines at the same z as buildings/plots — disable depth testing to avoid z-fighting
            depthCompare: 'always',
            depthWriteEnabled: false,
        },

        updateTriggers: {
            getColor: styleKey,
            getWidth: styleKey,
        },

        pickable: interaction?.pickable ?? false,
        autoHighlight: false, // we do custom highlighting
        onHover: onHoverId ? info => {
            //console.log("polygonLayer: ", layerId, info?.object?.id ?? null)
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

export default getPathLayer
