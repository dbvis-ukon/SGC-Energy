import React, {createContext, useContext, useEffect, useRef, useState} from "react";
import {
    DistrictAreaUseBackendType,
    PlotDataBackendType,
    BuildingDataBackendType,
    Building3dModelDataBackendType,
    GridDataBackendType,
} from "../api-handler/backend-data-types.ts";
import {InputHouseDataResponse, RetrofitDataResponse} from "../api-handler/optimization-data-types.ts";


interface DataContextType {
    areaUse: DistrictAreaUseBackendType[] | null;
    plots: PlotDataBackendType[] | null;
    buildings: BuildingDataBackendType[] | null;
    buildingModel3D: Building3dModelDataBackendType | null;
    grid: GridDataBackendType | null;
    retrofitHouses: InputHouseDataResponse[];
    retrofitMeasuresUsual: RetrofitDataResponse[];
    retrofitMeasuresAdvanced: RetrofitDataResponse[];

    // Flag to sync all the data loading in the beginning
    isReady: boolean;
}


// Create the context
const DataContext = createContext<DataContextType | undefined>(undefined);

// Create the Provider component
export const DataProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    // 2D Polygons
    const [currAreaUse, /*setCurrAreaUse*/] = useState<DistrictAreaUseBackendType[] | null>(null);
    const [currPlots, /*setCurrPlots*/] = useState<PlotDataBackendType[] | null>(null);
    const [currBuildings, /*setCurrBuildings*/] = useState<BuildingDataBackendType[] | null>(null);

    // 3D
    const [curr3dBuildings, /*setCurr3dBuildings*/] = useState<Building3dModelDataBackendType | null>(null);

    // Graph data
    const [currGrid, /*setCurrGrid*/] = useState<GridDataBackendType | null>(null);
    //const [currOSMStreets, /*setCurrOSMStreets*/] = useState<OSMStreetsResponse | null>(null);

    // Retrofit Data
    const [currRetrofitHouses, /*setCurrRetrofitHouses*/] = useState<InputHouseDataResponse[]>([]);
    const [currRetrofitMeasuresUsual, /*setCurrRetrofitMeasuresUsual*/] = useState<RetrofitDataResponse[]>([]);
    const [currRetrofitMeasuresAdvanced, /*setCurrRetrofitMeasuresAdvanced*/] = useState<RetrofitDataResponse[]>([]);

    // extra flags
    const hasRun = useRef(false);
    const [isReady, setIsReady] = useState(false);


    useEffect(() => {
        if (hasRun.current) return;
        hasRun.current = true;

        //const timeLogger = new TimeLogger();

        // Async Function for data loading on init
        (async () => {
            try {
                // Log before each await to see where it hangs/fails
                // console.log("[Provider] fetching area use…");
                //const new_areaUse = await getAreaUse();
                // timeLogger.log("area uses time")

                // console.log("[Provider] fetching Plots…");
                //const new_plots = await getPlots();
                // timeLogger.log("Plots time")

                // console.log("[Provider] fetching buildings…");
                //const new_buildings = await getBuildings();
                // timeLogger.log("buildings time")

                // console.log("[Provider] fetching 3D buildings…");
                //const new_3d_models = await get3DBuildings();
                // timeLogger.log("3D buildings time")

                // console.log("[Provider] fetching Grid…");
                //const new_grid = await getGrid();
                // timeLogger.log("Grid time")


                // setCurrAreaUse(new_areaUse.area_usage)
                // setCurrPlots(new_plots.plots)
                // setCurrBuildings(new_buildings.buildings)
                // setCurr3dBuildings(new_3d_models.building_3d_models)
                //
                // setCurrGrid(new_grid)


                // console.log("[Provider] fetching available retrofit houses…");
                // const new_retrofitHouses = await getAvailableRetrofitHouses();
                // timeLogger.log("available retrofit houses time")
                //
                // setCurrRetrofitHouses(new_retrofitHouses.houses)
                // setCurrRetrofitMeasuresUsual(new_retrofitHouses.measures_usual)
                // setCurrRetrofitMeasuresAdvanced(new_retrofitHouses.measures_advanced)



                setIsReady(true);
            } catch (err) {
                console.error("[Provider] Error loading data:", err);
            }
        })(); // define function and call it immediately
    }, []);

    return (
        <DataContext.Provider value={{
            areaUse: currAreaUse,
            plots: currPlots,
            buildings: currBuildings,
            buildingModel3D: curr3dBuildings,
            grid: currGrid,
            retrofitHouses: currRetrofitHouses,
            retrofitMeasuresUsual: currRetrofitMeasuresUsual,
            retrofitMeasuresAdvanced: currRetrofitMeasuresAdvanced,
            isReady
        }}>
            {children}
        </DataContext.Provider>
    );
};

// Custom hook for easy access
export const useDataContext = () => {
    const context = useContext(DataContext);
    if (!context) {
        throw new Error("useDataContext must be used within a DataProvider");
    }
    return context;
};