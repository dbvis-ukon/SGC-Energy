import {Color} from "@deck.gl/core";
import {Coord, MapPathFeatureType, MapPointFeatureType} from "../../component-vis/maps/base-map-vis/map-feature-types.ts";
import {BaseDisplayText} from "../../component-vis/maps/old-interaction-context/interaction-types.ts";
import {OSMStreetsResponse, RawGridEdge, RawOSMNode} from "../../api-handler/backend-data-types.ts";

export type OSMData = {
    osmNodeFeatures: MapPointFeatureType[],
    osmNodeMeta: Map<string, BaseDisplayText[]>;
    osmEdgeFeatures: MapPathFeatureType[]
    osmEdgeMeta: Map<string, BaseDisplayText[]>;
};

export function buildOSMStreetData(rawData: OSMStreetsResponse): OSMData {

    // TODO: optimize so we only loop over it once
    let coord_map = new Map<number, Coord>();

    const osmNodeFeatures: MapPointFeatureType[] = Object.entries(rawData.osm_points).map(([_, row]: [string, RawOSMNode]) => {
        let radius = 8;
        let color: Color = [153, 0, 76];
        const currCoord: Coord = row.geometry[0]

        coord_map.set(row.id, currCoord)

        return {kind: "point", id: String(row.id), geometry: currCoord, color, radius};
    });

    const osmNodeMeta = new Map<string, BaseDisplayText[]>();
    for (const [_, row] of Object.entries(rawData.osm_points) as [string, RawOSMNode][]) {

        const currKey: string = String(row.id)

        osmNodeMeta.set(currKey, [
            {label: 'ID', value: currKey},
            {label: 'isJunction', value: row.is_junction ? "True" : "False"},
        ]);
    }

    const osmEdgeFeatures: MapPathFeatureType[] = Object.entries(rawData.osm_edges).map(([key, row]: [string, RawGridEdge]) => {
        const path = row.node_ids.map((id: number) => coord_map.get(id) ?? [0, 0] as Coord);
        return {kind: "path", id: key, geometry: path, color: [102, 0, 102], width: 10};
    });

    const osmEdgeMeta = new Map<string, BaseDisplayText[]>();
    for (const [key, row] of Object.entries(rawData.osm_edges) as [string, RawGridEdge][]) {
        osmEdgeMeta.set(key, [
            {label: 'ID', value: key},
            {label: 'From', value: String(row.node_ids[0]) ?? ''},
            {label: 'To', value: String(row.node_ids[1]) ?? ''},
            {label: 'Cable ID', value: String(row.cable_type)},
            {label: 'Occurrence', value: String(row.occurrence)},
        ]);
    }

    return {osmNodeFeatures, osmNodeMeta, osmEdgeFeatures, osmEdgeMeta};
}
