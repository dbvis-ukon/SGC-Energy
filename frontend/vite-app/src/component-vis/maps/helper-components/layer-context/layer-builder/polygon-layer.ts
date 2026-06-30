import {PolygonLayer} from '@deck.gl/layers';
import {MapPolygonFeatureType,} from "../../../base-map-vis/map-feature-types.ts";
import {IdClickHandler, IdHoverHandler, IsHighlighted} from "../../../old-interaction-context/interaction-types.ts";
import {Color} from "@deck.gl/core";


type PolygonLayerOpts = {
    polygonFeatures: MapPolygonFeatureType[]
    layerId: string;
    isHighlighted: IsHighlighted;
    highlightColor: Color;
    triggerKey: string;
    onHoverId: IdHoverHandler;
    onClickId: IdClickHandler;
    extruded?: boolean;
    extrusionHeight?: number;
    depthTest?: boolean;
};


const getPolygonLayer = ({
                             polygonFeatures,
                             layerId,
                             isHighlighted,
                             highlightColor,
                             triggerKey,
                             onHoverId,
                             onClickId,
                             extruded = false,
                             extrusionHeight = 0,
                             depthTest = true,
                         }: PolygonLayerOpts): PolygonLayer<MapPolygonFeatureType> => {

    return new PolygonLayer<MapPolygonFeatureType>({
        id: layerId,
        data: polygonFeatures,
        getPolygon: (d: MapPolygonFeatureType) => d.geometry,
        getFillColor: (d: MapPolygonFeatureType) => (isHighlighted(layerId, d.id) ? highlightColor : d.color),
        getLineColor: (d: MapPolygonFeatureType) => (isHighlighted(layerId, d.id) ? [255, 255, 255] : d.lineColor),
        getLineWidth: (d: MapPolygonFeatureType) => d.lineWidth,
        lineWidthUnits: 'pixels',
        stroked: true,   // draw border
        filled: true,    // fill the polygon
        extruded, // set to true for 3D height
        getElevation: extrusionHeight, // set height here
        parameters: {
            depthWriteEnabled: depthTest
            //depthTest: false,
            //depthMask: false
        },
        updateTriggers: {
            getFillColor: triggerKey,
            getLineColor: triggerKey,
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

export default getPolygonLayer
