import {MapPolygonFeatureType} from "../../component-vis/maps/base-map-vis/map-feature-types.ts";
import {BaseDisplayText} from "../../component-vis/maps/old-interaction-context/interaction-types.ts";
import {BuildingDataBackendType} from "../../api-handler/backend-data-types.ts";

export type BuildingData = {
    buildingFeatures: MapPolygonFeatureType[];
    buildingMetaData: Map<string, BaseDisplayText[]>;
};

export function buildBuildingData(buildings: BuildingDataBackendType[]): BuildingData {

    // containers
    let buildingFeatures: MapPolygonFeatureType[] = []
    const buildingMetaData = new Map<string, BaseDisplayText[]>();

    for (const [key, row] of Object.entries(buildings) as [string, BuildingDataBackendType][]) {

        buildingFeatures.push(
            {
                kind: "polygon",
                id: String(row.id),
                geometry: row.geometry.coordinates,
                color: [68, 165, 198, 128],
                lineColor: [68, 85, 190],
                lineWidth: 2
            })

        const entries: BaseDisplayText[] = [
            { label: 'ID', value: String(row.id) },
        ];

        if (row.name) {
            entries.push({ label: 'Name', value: row.name});
        }

        if (row.raw_address) {
            entries.push({ label: 'Address (raw)', value: row.raw_address });
        }

        entries.push({ label: 'Use', value: row.building_use })
        entries.push({ label: 'Housing?', value: row.is_housing ? "Yes" : "No" })


        if (row.description) {
            entries.push({ label: 'Descr.', value: row.description });
        }

        if (row.plot_area) {
            entries.push({ label: 'Area', value: row.plot_area.toFixed(0) + " m²" })
        }

        buildingMetaData.set(key, entries)
    }
    return {buildingFeatures, buildingMetaData};
}
