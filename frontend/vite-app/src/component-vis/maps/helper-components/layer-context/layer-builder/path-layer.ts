import {PathLayer} from '@deck.gl/layers';
import {MapPathFeatureType} from "../../../base-map-vis/map-feature-types.ts";
import {IdClickHandler, IdHoverHandler, IsHighlighted} from "../../../old-interaction-context/interaction-types.ts";
import {Color} from "@deck.gl/core";


type PathLayerOpts = {
    pathFeatures: MapPathFeatureType[]
    layerId: string;
    triggerKey: string;
    isHighlighted?: IsHighlighted;
    highlightColor?: Color;
    onHoverId?: IdHoverHandler;
    onClickId?: IdClickHandler;
    widthUnits?: "meters" | "pixels";
    hasRoundedEnd?: boolean;
    isPickable?: boolean;
};

// No operation handlers, so we can make the functions optional (makes layers with pickable = False not confusing)
const noopHover: IdHoverHandler = () => {};
const noopClick: IdClickHandler = () => {};
const noopHighlightCheck: IsHighlighted = () => {return false}

const getPathLayer = ({
                          pathFeatures,
                          layerId,
                          triggerKey,
                          isHighlighted = noopHighlightCheck,
                          highlightColor = [0,0,0],
                          onHoverId = noopHover, // always defined but maybe not doing anything!
                          onClickId = noopClick,
                          widthUnits = "meters",
                          hasRoundedEnd = false,
                          isPickable = true
                      }: PathLayerOpts): PathLayer<MapPathFeatureType> => {

    return new PathLayer<MapPathFeatureType>({
        id: layerId,
        data: pathFeatures,
        getPath: (d: MapPathFeatureType) => d.geometry,
        getColor: (d: MapPathFeatureType) => (isHighlighted(layerId, d.id) ? highlightColor : d.color),
        getWidth: (d: MapPathFeatureType) => d.width,
        widthUnits: widthUnits,
        capRounded: hasRoundedEnd,
        updateTriggers: {
            getColor: triggerKey,
        },
        pickable: isPickable,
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

export default getPathLayer
