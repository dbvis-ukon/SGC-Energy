import React, {useEffect, useState} from "react";
import {MapThemeType} from "./map-theme-helper.ts";
import {useScenarioState} from "../../data/scenario-context/ScenarioContextManager.tsx";
import {useScenarioParameterState} from "../../data/parameter-context/ScenarioParameterContext.tsx";
import {ScenarioOption} from "../../data/scenario-context/scenario-types.ts";


interface MapThemeContextProps {
    mapTheme: MapThemeType,
    setMapTheme: (newMapTheme: MapThemeType) => void,
}


const MapThemeContext = React.createContext<MapThemeContextProps | undefined>(undefined);

export const useMapThemeContext = () => {
    const context = React.useContext(MapThemeContext);
    if (!context) {
        throw new Error("useMapThemeContext must be used within a MapThemeProvider");
    }
    return context;
};

export const MapThemeProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    const {selectedScenarioOption} = useScenarioState();
    const {customEditing} = useScenarioParameterState()

    const [currMapTheme, setCurrMapTheme] = useState<MapThemeType>(MapThemeType.scenario)

    useEffect(() => {
        if (customEditing.active) {
            setCurrMapTheme(MapThemeType.blueprint)
        } else if (selectedScenarioOption === ScenarioOption.input) {
            setCurrMapTheme(MapThemeType.input)
        } else {
            // Fallback:
            setCurrMapTheme(MapThemeType.scenario)
        }
    }, [selectedScenarioOption, customEditing])

    return (
        <MapThemeContext.Provider value={{
            mapTheme: currMapTheme,
            setMapTheme: setCurrMapTheme,
        }}>
            {children}
        </MapThemeContext.Provider>
    );
};
