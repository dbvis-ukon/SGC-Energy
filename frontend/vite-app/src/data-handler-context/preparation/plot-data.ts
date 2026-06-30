import {
    MapPolygonFeatureType
} from "../../component-vis/maps/base-map-vis/map-feature-types.ts";
import {BaseDisplayText} from "../../component-vis/maps/old-interaction-context/interaction-types.ts";
import {
    PlotDataBackendType,
    DistrictAreaUseBackendType,
} from "../../api-handler/backend-data-types.ts";

export type AreaUseData = {
    areaFeatures: MapPolygonFeatureType[];
    areaMetaData: Map<string, BaseDisplayText[]>;
};

export type PlotData = {
    plotFeatures: MapPolygonFeatureType[];
    plotMetaData: Map<string, BaseDisplayText[]>;
};

export type LandUseData = {
    areaData: AreaUseData,
    plotData: PlotData;
}

export function buildAreaUseData(rawAreaUseData: DistrictAreaUseBackendType[]): AreaUseData {

    let areaFeatures: MapPolygonFeatureType[] = []
    const areaMetaData = new Map<string, BaseDisplayText[]>();

    for (const [key, row] of Object.entries(rawAreaUseData) as [string, DistrictAreaUseBackendType][]) {

        areaFeatures.push(
            {
                kind: "polygon",
                id: String(row.id),
                geometry: row.geometry.coordinates,
                color: [208, 240, 192, 64],
                lineColor: [62, 180, 137],
                lineWidth: 2
            })

        const entries: BaseDisplayText[] = [
            { label: 'ID', value: String(row.id) },
            { label: 'Use', value: row.area_use },
        ];

        if (row.description) {
            entries.push({ label: 'Descr.', value: row.description });
        }

        areaMetaData.set(key, entries);
    }

    return {areaFeatures, areaMetaData};
}


export function buildPlotData(rawPlotData: PlotDataBackendType[]): PlotData {

    // containers
    let plotFeatures: MapPolygonFeatureType[] = []
    const plotMetaData = new Map<string, BaseDisplayText[]>();

    for (const [key, row] of Object.entries(rawPlotData) as [string, PlotDataBackendType][]) {

        plotFeatures.push(
            {
                kind: "polygon",
                id: String(row.id),
                geometry: row.geometry.coordinates,
                color: [208, 240, 192, 64],
                lineColor: [62, 180, 137],
                lineWidth: 2
            })

        const entries: BaseDisplayText[] = [
            { label: 'ID', value: String(row.id) },
            { label: 'Plot Num.', value: row.plot_identifier },
            { label: 'Use', value: row.area_use },
        ];

        if (row.description) {
            entries.push({ label: 'Descr.', value: row.description });
        }

        if (row.plot_area) {
            entries.push({ label: 'Area', value: row.plot_area.toFixed(0) + " m²" })
        }

        plotMetaData.set(key, entries)
    }
    return {plotFeatures, plotMetaData};
}



export function buildLandUseData(rawAreaUseData: DistrictAreaUseBackendType[], rawPlotData: PlotDataBackendType[]): LandUseData {
    const newAreaUseData: AreaUseData = buildAreaUseData(rawAreaUseData)
    const newPlotData: PlotData = buildPlotData(rawPlotData)

    return {areaData: newAreaUseData, plotData: newPlotData,}
}
