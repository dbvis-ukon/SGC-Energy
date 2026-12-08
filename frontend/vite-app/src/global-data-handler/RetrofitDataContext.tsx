import React, {useContext, useEffect, useMemo, useState} from "react";
import {getAvailableRetrofitHouses, getPlotData} from "../api-handler/optimization-data-requests.ts";
import {InputHouseDataResponse, RetrofitDataResponse} from "../api-handler/optimization-data-types.ts";
import {IndexedBuildingData} from "../api-handler/backend-data-types.ts";
import {useScopeState} from "./semantic-scope/SemanticScopeContextManager.tsx";
import {buildingIdOf, quarterIdOf} from "./semantic-scope/scope-levels.ts";
import {useQuarterContext} from "./QuarterContext.tsx";
import {useBuildingDataContext} from "./BuildingDataContext.tsx";
import {DataStatus, makeIndexable} from "./data-helper.ts";


type RetrofitHouseData = {
    retrofitHouses: InputHouseDataResponse[];
    retrofitMeasuresUsual: RetrofitDataResponse[];
    retrofitMeasuresAdvanced: RetrofitDataResponse[];
};

interface RetrofitDataContextProps extends RetrofitHouseData {
    // Quarter the retrofit calculator shows. Follows the map's quarter, but can be switched in the calculator.
    retrofitQuarterId: string | null;
    setRetrofitQuarterId: (quarterId: string) => void;
    // the calculator shows the map's quarter, so clicking a building on the map opens it here
    followsMap: boolean;
    // buildings of the retrofit quarter (labels and portraits), the map's ones when it's the same quarter
    buildings: IndexedBuildingData;
    retrofitDataStatus: DataStatus;
}

const EMPTY_HOUSE_DATA: RetrofitHouseData = {retrofitHouses: [], retrofitMeasuresUsual: [], retrofitMeasuresAdvanced: []};
const EMPTY_BUILDINGS: IndexedBuildingData = {};

const RetrofitDataContext = React.createContext<RetrofitDataContextProps | undefined>(undefined);

export const useRetrofitDataContext = () => {
    const context = useContext(RetrofitDataContext);
    if (!context) throw new Error("useRetrofitDataContext must be used within a RetrofitDataProvider");
    return context;
};

/** Retrofit data is stored per quarter, and overlapping quarters hold the same buildings twice (see the TODO on
 *  opt's DataStore), so the calculator works on one quarter at a time: the map's one, or one picked in the calculator. */
export const RetrofitDataProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const {scope} = useScopeState();
    const scopeQuarterId = quarterIdOf(scope);
    const scopeBuildingId = buildingIdOf(scope);
    const {defaultQuarterId} = useQuarterContext();
    const {buildings: mapBuildings, buildingDataStatus: mapBuildingStatus} = useBuildingDataContext();

    // picked in the calculator; entering a quarter or picking a building on the map takes over again
    const [pickedQuarterId, setPickedQuarterId] = useState<string | null>(null);
    useEffect(() => {
        if (scopeQuarterId) setPickedQuarterId(scopeQuarterId);
    }, [scopeQuarterId, scopeBuildingId]);

    const retrofitQuarterId = pickedQuarterId ?? scopeQuarterId ?? defaultQuarterId;
    const followsMap = retrofitQuarterId !== null && retrofitQuarterId === scopeQuarterId;

    // ── houses and measures of the retrofit quarter ──
    const [houseStore, setHouseStore] = useState<{ key: string, data: RetrofitHouseData } | null>(null);
    const [houseFailed, setHouseFailed] = useState<string | null>(null);

    useEffect(() => {
        if (retrofitQuarterId === null) return;
        let cancelled = false;
        (async () => {
            try {
                const result = await getAvailableRetrofitHouses(retrofitQuarterId);
                if (cancelled) return;
                setHouseStore({
                    key: retrofitQuarterId,
                    data: {
                        retrofitHouses: result.houses,
                        retrofitMeasuresUsual: result.measures_usual,
                        retrofitMeasuresAdvanced: result.measures_advanced,
                    },
                });
            } catch (error) {
                if (cancelled) return;
                console.error("[RetrofitDataProvider] loading retrofit houses failed:", error);
                setHouseFailed(retrofitQuarterId);
            }
        })();
        return () => {
            cancelled = true;
        };
    }, [retrofitQuarterId]);

    // ── buildings: reuse the map's when it's the same quarter, otherwise load them for the retrofit quarter ──
    const [buildingStore, setBuildingStore] = useState<{ key: string, data: IndexedBuildingData } | null>(null);
    const [buildingFailed, setBuildingFailed] = useState<string | null>(null);

    useEffect(() => {
        if (retrofitQuarterId === null || followsMap) return;
        let cancelled = false;
        (async () => {
            try {
                const result = await getPlotData(retrofitQuarterId);
                if (cancelled) return;
                setBuildingStore({key: retrofitQuarterId, data: makeIndexable(result.buildings, "id")});
            } catch (error) {
                if (cancelled) return;
                console.error("[RetrofitDataProvider] loading buildings failed:", error);
                setBuildingFailed(retrofitQuarterId);
            }
        })();
        return () => {
            cancelled = true;
        };
    }, [retrofitQuarterId, followsMap]);

    const houseData = houseStore?.key === retrofitQuarterId ? houseStore.data : null;
    const ownBuildings = buildingStore?.key === retrofitQuarterId ? buildingStore.data : null;
    const buildings = followsMap
        ? (mapBuildingStatus === DataStatus.ready ? mapBuildings : null)
        : ownBuildings;

    const retrofitDataStatus: DataStatus =
        retrofitQuarterId !== null && (houseFailed === retrofitQuarterId || (!followsMap && buildingFailed === retrofitQuarterId))
            ? DataStatus.error
            : houseData && buildings ? DataStatus.ready : DataStatus.pending;

    const value = useMemo((): RetrofitDataContextProps => ({
        ...(houseData ?? EMPTY_HOUSE_DATA),
        retrofitQuarterId,
        setRetrofitQuarterId: setPickedQuarterId,
        followsMap,
        buildings: buildings ?? EMPTY_BUILDINGS,
        retrofitDataStatus,
    }), [houseData, retrofitQuarterId, followsMap, buildings, retrofitDataStatus]);

    return (
        <RetrofitDataContext.Provider value={value}>
            {children}
        </RetrofitDataContext.Provider>
    );
};
