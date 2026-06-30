import {Color} from "@deck.gl/core";
import {
    Coord,
    MapPathFeatureType,
    MapPointFeatureType,
    MultiMapPathFeatureType
} from "../../component-vis/maps/base-map-vis/map-feature-types.ts";
import {BaseDisplayText} from "../../component-vis/maps/old-interaction-context/interaction-types.ts";
import {AbstractClusteredNetworkResponse, AbstractEdge, AbstractNode} from "../../api-handler/backend-data-types.ts";


function pushToMap(map: { [key: string]: any }, key: string, value: any) {
    if (!map[key]) {
        map[key] = [];
    }
    map[key].push(value);
}

export type AbstractNetworkData = {
    abstractNodeFeatures: MapPointFeatureType[];
    abstractNodeMeta: Map<string, BaseDisplayText[]>;
    abstractEdgeFeatures: MultiMapPathFeatureType;
    abstractEdgeMeta: Map<string, BaseDisplayText[]>;
};

export function buildAbstractNetwork(rawData: AbstractClusteredNetworkResponse): AbstractNetworkData {

    const excludedEdgeIds: Set<number> = new Set([
        790, 812, 799, 808, 811, 789, 796, 804, 794, 815, 807, 802, 810, 805, 788, 798, 806, 803, 814, 809, 814, 775,
        777, 786, 795, 787, 778, 797, 813, 783, 779, 792, 800, 782, 776, 780, 781, 791, 785, 793, 801, 784, 774, 583,
        408, 410, 412, 414, 406, 407, 409, 411, 413, 50, 51, 52, 403, 405, 404, 402, 343, 581, 67, 159
    ])
    const excludedNodeIds: Set<number> = new Set([
        778, 763, 787, 765, 774, 772, 796, 783, 775, 799, 766, 777, 784, 773, 803, 792, 782, 762, 780, 770, 767, 795,
        801, 785, 781, 771, 790, 788, 764, 776, 793, 798, 786, 794, 768, 797, 779, 802, 769, 791, 789, 800, 170, 94, 148,
        569, 571, 397, 399, 401, 403, 395, 400, 58, 57, 393, 333, 392, 588, 590
    ])


    let coord_map = new Map<number, Coord>();

    const abstractNodeFeatures: MapPointFeatureType[] = []
    const abstractNodeMeta = new Map<string, BaseDisplayText[]>();

    for (const row of Object.values(rawData.nodes.left) as AbstractNode[]) {
        coord_map.set(row.node_id, row.coord)
    }
    for (const row of Object.values(rawData.nodes.right) as AbstractNode[]) {
        coord_map.set(row.node_id, row.coord)
    }
    for (const row of Object.values(rawData.nodes.base) as AbstractNode[]) {

        const key = row.node_id
        //const currStringKey: string = String(key);
        const currName = row.name
        let displayName = currName

        let radius = 5;
        let color: Color = [62, 180, 137];
        const currCoord: Coord = row.coord;

        coord_map.set(key, currCoord);

        if (!excludedNodeIds.has(key))
            if (currName == "Trafo" || currName == "Verteiler") {

                if (currName == "Trafo") {
                    color = [253, 150, 76]
                    radius = 10
                    displayName = "Trafos (6)" // hardcoded since we ignore some and want the count to be consistent
                } else if (currName == "Verteiler") {
                    color = [248, 222, 126]
                    radius = 7
                    displayName = "Verteiler (25)" // see above for "Trafos"
                } else {
                    color = [0, 0, 0, 0]
                }


                abstractNodeFeatures.push({
                    kind: "point",
                    id: currName,
                    geometry: currCoord,
                    color,
                    radius
                });
            }

        abstractNodeMeta.set(currName, [
            {label: 'Knotentyp:', value: displayName},
        ]);
    }

    const abstractEdgeFeatures: MultiMapPathFeatureType = {};
    const abstractEdgeMeta = new Map<string, BaseDisplayText[]>();

    for (const row of Object.values(rawData.edges.left) as AbstractEdge[]) {

        const translated_edge_id = row.edge_id - rawData.edges.base.length

        if (!excludedEdgeIds.has(translated_edge_id)) {
            pushToMap(abstractEdgeFeatures,
                "parallel_elec",
                {
                    kind: "path",
                    id: String(translated_edge_id),
                    geometry: row.node_ids.map((id: number) => coord_map.get(id) ?? [0, 0] as Coord),
                    color: [255, 245, 190],
                    width: 1
                } as MapPathFeatureType
            )
        }
    }

    for (const row of Object.values(rawData.edges.right) as AbstractEdge[]) {

        const translated_edge_id = row.edge_id - rawData.edges.base.length - rawData.edges.left.length

        if (!excludedEdgeIds.has(translated_edge_id)) {
            pushToMap(abstractEdgeFeatures,
                "parallel_heat",
                {
                    kind: "path",
                    id: String(translated_edge_id),
                    geometry: row.node_ids.map((id: number) => coord_map.get(id) ?? [0, 0] as Coord),
                    color: [255, 180, 180],
                    width: 1
                } as MapPathFeatureType
            )
        }
    }

    for (const row of Object.values(rawData.edges.base) as AbstractEdge[]) {

        const key = String(row.edge_id)

        if (!excludedEdgeIds.has(row.edge_id)) {
            pushToMap(abstractEdgeFeatures,
                "only_elec",
                {
                    kind: "path",
                    id: key,
                    geometry: row.node_ids.map((id: number) => coord_map.get(id) ?? [0, 0] as Coord),
                    color: [255, 235, 150],
                    width: 1.5
                } as MapPathFeatureType
            )
        }


        abstractEdgeMeta.set(key, [
            {label: 'ID', value: key},
            {label: 'From', value: String(row.node_ids[0]) ?? ''},
            {label: 'To', value: String(row.node_ids[1]) ?? ''},
        ]);
    }

    return {abstractNodeFeatures, abstractNodeMeta, abstractEdgeFeatures, abstractEdgeMeta};
}
