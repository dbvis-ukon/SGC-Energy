import {Color} from "@deck.gl/core";
import {MapPathFeatureType, MapPointFeatureType} from "../../component-vis/maps/base-map-vis/map-feature-types.ts";
import {BaseDisplayText} from "../../component-vis/maps/old-interaction-context/interaction-types.ts";
import {GridDataBackendType, RawGridEdge, RawGridNode} from "../../api-handler/backend-data-types.ts";

export type GridData = {
    nodes: NodeData,
    edges: EdgeData,
}

export type NodeData = {
    nodeFeatures: MapPointFeatureType[];
    nodeMetaData: Map<string, BaseDisplayText[]>;
    coordMap: Map<string, [number, number]>;
};

export type EdgeData = {
    edgeFeatures: MapPathFeatureType[];
    edgeMetaData: Map<string, BaseDisplayText[]>;
};


export function buildGridNodeData(gridNodes: RawGridNode[]): NodeData {

    // containers
    let nodeFeatures: MapPointFeatureType[] = []
    const nodeMetaData = new Map<string, BaseDisplayText[]>();
    const coordMap = new Map<string, [number, number]>();

    for (const [key, row] of Object.entries(gridNodes) as [string, RawGridNode][]) {
        let radius = 1;
        let color: Color = [111, 0, 211];

        if (row.type == "Secondary Substation: Star" || row.type == "Secondary Substation: LV Distribution") {
            radius = 7;
            color = [255, 0, 0];
        } else if (row.type == "Secondary Substation: Breaker") {
            radius = 4;
            color = [65, 105, 225]
        }
        nodeFeatures.push({kind: "point", id: key, geometry: row.coord, color, radius})
        coordMap.set(String(row.node_id), row.coord)

        if (row.coord[0] == undefined || row.coord[1] == undefined) {
            console.error("coord undefined for " + key + " in " + row.coord);
        }

        nodeMetaData.set(key, [
            {label: 'ID', value: String(row.node_id)},
            {label: 'Name', value: row.name},
            {label: 'Type', value: row.type},
            {label: 'Net ID', value: String(row.sub_net_id)},
            //{label: 'Coord', value: String(row.coord)},
        ]);
    }

    return {nodeFeatures, nodeMetaData, coordMap};
}

export function buildGridEdgeData(gridEdges: RawGridEdge[], coordMap: Map<string, [number, number]>): EdgeData {

    let edgeFeatures: MapPathFeatureType[] = []
    const edgeMetaData = new Map<string, BaseDisplayText[]>();

    for (const [key, row] of Object.entries(gridEdges) as [string, RawGridEdge][]) {

        const path = row.node_ids.map(
            (id: number) => {
                const newCoord = coordMap.get(String(id))

                if (newCoord == undefined) {
                    return [0,0] as [number, number];
                }
                return newCoord
            }
        );
        edgeFeatures.push({kind: "path", id: key, geometry: path, color: [147, 202, 237], width: 2})

        edgeMetaData.set(key, [
            {label: 'ID', value: key},
            {label: 'From', value: String(row.node_ids[0]) ?? ''},
            {label: 'To', value: String(row.node_ids[1]) ?? ''},
            {label: 'Cable ID', value: String(row.cable_type)},
            {label: 'Occurrence', value: String(row.occurrence)},
            {label: 'Net ID', value: String(row.sub_net_id)},
        ]);
    }

    return {edgeFeatures, edgeMetaData};
}

export function buildGridData(rawGridData: GridDataBackendType): GridData {
    const newNodeData: NodeData = buildGridNodeData(rawGridData.nodes)
    const newEdgeData: EdgeData = buildGridEdgeData(rawGridData.edges, newNodeData.coordMap)

    return {nodes: newNodeData, edges: newEdgeData}
}
