import {useStaticDataContext} from "../../../../../global-data-handler/StaticDataContextManager.tsx";
import {useBuildingDataContext} from "../../../../../global-data-handler/BuildingDataContext.tsx";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import {useScenarioState} from "../../../contexts/data/scenario-context/ScenarioContextManager.tsx";
import {ScenarioStatus} from "../../../contexts/data/scenario-context/scenario-types.ts";
import {useScenarioParameterState} from "../../../contexts/data/parameter-context/ScenarioParameterContext.tsx";
import {useDataMappingContext} from "../../../contexts/data/derived/DataMappingContextManager.tsx";
import {useDataInfoContentContext} from "../../../contexts/data/derived/DataInfoContentContextManager.tsx";
import {useScopeState} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";


export const MapLoadingState = {
    none: 'none',
    baseMapLoading: 'mapLoading',
    baseDataLoading: 'dataLoading',
    scenarioLoading: 'scenarioLoading',
}

export type MapLoadingState = (typeof MapLoadingState)[keyof typeof MapLoadingState];

// TODO: differentiate Solving


export const useMapLoadingState = (deckGlMapLoading: boolean): MapLoadingState => {
    const {staticDataStatus} = useStaticDataContext();
    const {buildingDataStatus} = useBuildingDataContext();
    const {dataMappingStatus} = useDataMappingContext()
    const {scenarioContentStatus} = useDataInfoContentContext();
    const {scenarioStatus, selectedScenarioOption} = useScenarioState()
    const {customEditing} = useScenarioParameterState();
    const {scope} = useScopeState();

    // the quarter overview loads no quarter data, only the base map can be pending there
    if (scope.level === ScopeLevel.QuarterOverview) {
        return deckGlMapLoading ? MapLoadingState.baseMapLoading : MapLoadingState.none;
    }


    const baseDataLoading: boolean = staticDataStatus !== DataStatus.ready
        || buildingDataStatus !== DataStatus.ready
        || dataMappingStatus !== DataStatus.ready
    const scenarioLoading: boolean = (scenarioStatus[selectedScenarioOption] !== ScenarioStatus.ready
        || scenarioContentStatus !== DataStatus.ready
    ) && !customEditing.active

    //console.log("loading determine: ", deckGlMapLoading, baseDataLoading, scenarioLoading);

    if (deckGlMapLoading) {
        return MapLoadingState.baseMapLoading;
    } else if (baseDataLoading) {
        return MapLoadingState.baseDataLoading;
    } else if (scenarioLoading) {
        return MapLoadingState.scenarioLoading;
    } else {
        // fail open so there aren't indefinite loading cycles for special cases like edit mode, input or failed solver
        return MapLoadingState.none
    }

}