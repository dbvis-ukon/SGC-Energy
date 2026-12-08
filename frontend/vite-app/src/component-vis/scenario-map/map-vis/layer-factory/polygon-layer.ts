import {PolygonLayer} from '@deck.gl/layers';
import {MapPolygonFeatureType,} from "../../base-map-vis/map-feature-types.ts";
import {IdHoverHandler} from "../../contexts/interaction/interaction-types.ts";
import {PolygonStyle} from "../style-helper/map-style-types.ts";
import {layerInteraction} from "../style-helper/map-interaction-types.ts";


type PolygonLayerOpts = {
    polygonFeatures: MapPolygonFeatureType[]
    layerId: string;
    style: PolygonStyle;
    interaction?: layerInteraction;
    onHoverId?: IdHoverHandler;
};


const getPolygonLayer = (
    {
        polygonFeatures,
        layerId,
        style,
        interaction,
        onHoverId,
    }: PolygonLayerOpts
): PolygonLayer<MapPolygonFeatureType> => {

    const {fillColorForId, lineColorForId, lineWidthForId, extrusionHeightForId, flags, styleKey} = style;
    const {filled, stroked, extruded, wireframe, lineWidthUnits, lineWidthMinPixels} = flags;

    return new PolygonLayer<MapPolygonFeatureType>({
        id: layerId,
        data: polygonFeatures,

        getPolygon: (d: MapPolygonFeatureType) => d.geometry,
        getFillColor: (d: MapPolygonFeatureType) => fillColorForId(d.id),
        getLineColor: (d: MapPolygonFeatureType) => lineColorForId(d.id),
        getLineWidth: (d: MapPolygonFeatureType) => lineWidthForId(d.id),
        getElevation: (d: MapPolygonFeatureType) => extrusionHeightForId(d.id),

        filled,             // fill the polygon
        stroked,            // draw border
        extruded,           // set to true for simple 3D height of polygon surface
        wireframe,          // deck.gl only draws the flat "stroked" border via wireframe once extruded is true
        lineWidthUnits,     // outline units, pixels means equal size across zoom, metric units mean real world sizes
        lineWidthMinPixels, // outline min width, can be used to prevent the line from getting to thin when zoomed out

        // Render params
        parameters: {
            depthWriteEnabled: flags.depthWrite
        },

        material: flags.material,
        updateTriggers: {
            getFillColor: styleKey,
            getLineColor: styleKey,
            getLineWidth: styleKey,
            getElevation: styleKey,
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

export default getPolygonLayer
