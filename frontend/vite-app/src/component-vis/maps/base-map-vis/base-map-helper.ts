import {Coord, MapPathFeatureType, MapPointFeatureType, MapPolygonFeatureType,} from "./map-feature-types.ts";
import {MapViewState} from "@deck.gl/core";


type MapFeature = MapPointFeatureType | MapPathFeatureType | MapPolygonFeatureType;

const KONSTANZ_LAT = 47.656533
const KONSTANZ_LON = 9.1729927

export type MapViewStateProps = {
    initViewState: MapViewState;
    applyViewStateConstraints: (viewState: MapViewState) => MapViewState;
};

/**
 * extract the center of the provided features and set it with other props into the initViewState
 */
export const getMapViewProperties = <T extends MapFeature>(mapFeatures?: T[]): MapViewStateProps => {

    const lats: number[] = [];
    const lons: number[] = [];

    if (mapFeatures == undefined) {
        lons.push(KONSTANZ_LON)
        lats.push(KONSTANZ_LAT)
    } else {
        switch (mapFeatures[0].kind) {
            case "point":
                (mapFeatures as MapPointFeatureType[]).forEach((feature: MapPointFeatureType) => {
                    const currCoord: Coord = feature.geometry

                    lons.push(currCoord[0])
                    lats.push(currCoord[1])
                })
                break;
            case "path":
                (mapFeatures as MapPathFeatureType[]).forEach((feature: MapPathFeatureType) => {
                    (feature.geometry).forEach((currCoord: Coord) => {
                        lons.push(currCoord[0])
                        lats.push(currCoord[1])
                    })
                })
                break;
            case "polygon":
                (mapFeatures as MapPolygonFeatureType[]).forEach((feature: MapPolygonFeatureType) => {
                    // the first array of coords is the outer hull, the remaining ones are holes!
                    (feature.geometry[0]).forEach((currCoord: Coord) => {
                        lons.push(currCoord[0])
                        lats.push(currCoord[1])
                    })
                })
                break;
            default:
                lons.push(KONSTANZ_LON)
                lats.push(KONSTANZ_LAT)
        }
    }

    // get min and max for later calculation
    const [minLat, minLon] = [Math.min(...lats), Math.min(...lons)]
    const [maxLat, maxLon] = [Math.max(...lats), Math.max(...lons)]

    // keep at least 3 decimal points as the coords are very sensitive to changes
    const centerLat = (minLat + maxLat) / 2.0000
    const centerLon = (minLon + maxLon) / 2.0000

    const initViewState: MapViewState = {
        latitude: centerLat,
        longitude: centerLon,
        zoom: 18,
        minZoom: 16,
        maxZoom: 24,
        minPitch: 0,
        maxPitch: 0,
        pitch: 0,
        bearing: 0
    };


    function applyViewStateConstraints(viewState: MapViewState): MapViewState {
        return {
            ...viewState,
            longitude: Math.min(maxLon, Math.max(minLon, viewState.longitude)),
            latitude: Math.min(maxLat, Math.max(minLat, viewState.latitude))
        };
    }

    return {initViewState, applyViewStateConstraints}
}