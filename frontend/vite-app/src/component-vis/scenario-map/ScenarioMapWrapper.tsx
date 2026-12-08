import React from "react";

import ScenarioMapLayout from "./ScenarioMapLayout.tsx";
import {ParameterSelectorProvider} from "./contexts/data/parameter-context/ScenarioParameterContext.tsx";
import {ScenarioProvider} from "./contexts/data/scenario-context/ScenarioContextManager.tsx";
import {DataMappingProvider} from "./contexts/data/derived/DataMappingContextManager.tsx";
import {DataInfoContentProvider} from "./contexts/data/derived/DataInfoContentContextManager.tsx";
import {DataColorAndNumberMapProvider} from "./contexts/data/derived/DataColorAndNumberMapContextManager.tsx";


const ScenarioMapWrapper: React.FC = () => {

    //console.log("Render Wrapper");

    return (
        <>

            <ParameterSelectorProvider> {/* truly disconnected should sit under scope*/}
                <ScenarioProvider>  {/* Starts on quarterId change */}
                    <DataMappingProvider> {/* needs BuildingData and Input/Output Scenario */}
                        <DataInfoContentProvider> {/* same ^^ + mappings */}
                            <DataColorAndNumberMapProvider> {/* same ^^ + mappings */}
                                <ScenarioMapLayout/>
                            </DataColorAndNumberMapProvider>
                        </DataInfoContentProvider>
                    </DataMappingProvider>
                </ScenarioProvider>
            </ParameterSelectorProvider>
        </>
    )
};


export default ScenarioMapWrapper;