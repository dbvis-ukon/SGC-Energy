import {ApiTarget, getBasePath, getErrorMessage} from "./base-data-requests.ts";
import axios from "axios";
import {
    AvailableRetrofitHouseResponse,
    CleanStreetNetworkResponse,
    CustomHouseInputDataRequest,
    DNCatalog,
    DNCatalogResponse,
    FeatureFlags,
    FeatureFlagsResponse,
    QuarterListResponse,
    InputHouseDataResponse,
    MeasureCatalogResponse,
    MergedBuildingLookup,
    NetworkParams,
    NetworkParamsResponse,
    RebuildHouseOptions,
    RebuildHouseRequest,
    RebuildHouseResponse,
    RetrofitCostsUserParameters,
    RetrofitDataResponse,
    RetrofitSolutionResponse,
    ScenarioNetworkInput,
    ScenarioNetworkInputResponse,
    ScenarioSolveRawResponse,
    ScenarioSolveRequest,
    ScenarioSolveResponse,
    StreetNetwork
} from "./optimization-data-types.ts";
import {CleanedPlotDataPayload} from "./backend-data-types.ts";


//////////////////////////////////////////////////////////////////////////////////////////////
//// Basic plot and building data:

// Every request on quarter data names its quarter (opt keeps one data store per quarter)
const quarterParams = (quarterId: string) => ({params: {quarter_id: quarterId}});

export const getPlotData = async (quarterId: string): Promise<CleanedPlotDataPayload> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<CleanedPlotDataPayload>(
            `${basePath}/data/cleaned_plot_data`, quarterParams(quarterId),
        );
        return response.data;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}


//////////////////////////////////////////////////////////////////////////////////////////////
//// Retrofit Model:


export const getRetrofitCostParameters = async (): Promise<RetrofitCostsUserParameters> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<RetrofitCostsUserParameters>(
            `${basePath}/retrofit/cost_parameters`
        );
        return response.data;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getMeasureCatalog = async (): Promise<MeasureCatalogResponse> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<MeasureCatalogResponse>(
            `${basePath}/retrofit/measure_catalog`
        );
        return response.data;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getAvailableRetrofitHouses = async (quarterId: string): Promise<AvailableRetrofitHouseResponse> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<AvailableRetrofitHouseResponse>(
            `${basePath}/retrofit/available_houses`, quarterParams(quarterId),
        );
        return response.data;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getCustomRetrofitSolution = async (
    quarterId: string,
    existingID: number,
    customInputHouse: InputHouseDataResponse,
    customRetrofit: RetrofitDataResponse,
    costParams: RetrofitCostsUserParameters
): Promise<RetrofitSolutionResponse> => {

    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.post<RetrofitSolutionResponse>(
            `${basePath}/retrofit/custom_result`,
            {
                existing_id: existingID,
                new_input: customInputHouse,
                new_retrofit: customRetrofit,
                cost_params: costParams,
            } as CustomHouseInputDataRequest,
            quarterParams(quarterId),
        );
        return response.data;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

// Rebuild a house with another IWU size/age class and optional attic/heritage overrides.
export const rebuildRetrofitHouse = async (
    quarterId: string,
    id: number,
    iwuSize: string,
    iwuAge: string,
    options: RebuildHouseOptions
): Promise<RebuildHouseResponse> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.post<RebuildHouseResponse>(
            `${basePath}/retrofit/rebuild_house`,
            {
                id: id,
                iwu_size: iwuSize,
                iwu_age: iwuAge,
                attic_heated: options.atticHeated,
                heritage_protected: options.heritageProtected,
            } as RebuildHouseRequest,
            quarterParams(quarterId),
        );
        return response.data;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}


//////////////////////////////////////////////////////////////////////////////////////////////
//// Scenario Model:

export const getBuildingLookup = async (quarterId: string): Promise<MergedBuildingLookup> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<MergedBuildingLookup>(
            `${basePath}/model/building_lookup`, quarterParams(quarterId),
        );
        return response.data;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getOptStreetNetwork = async (quarterId: string): Promise<StreetNetwork> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<CleanStreetNetworkResponse>(
            `${basePath}/model/street_network`, quarterParams(quarterId),
        );
        return response.data.result;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getNetworkParams = async (): Promise<NetworkParams> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<NetworkParamsResponse>(
            `${basePath}/model/params`
        );
        return response.data.result;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getDnCatalog = async (): Promise<DNCatalog> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<DNCatalogResponse>(
            `${basePath}/model/dn_catalog`
        );
        return response.data.result;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getInputScenario = async (quarterId: string): Promise<ScenarioNetworkInput> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<ScenarioNetworkInputResponse>(
            `${basePath}/model/base_state`, quarterParams(quarterId),
        );
        return response.data.result;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

// Mirrors the effective scenario lock of the UI (set by the FeatureFlagProvider), starts locked until known.
// Second guard against UI bugs only, the opt-backend enforces the lock itself.
let scenarioLockActive = true;
export const setScenarioLockForRequests = (locked: boolean) => {
    scenarioLockActive = locked;
}

export const getQuarters = async (): Promise<QuarterListResponse["result"]> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<QuarterListResponse>(
            `${basePath}/model/quarters`
        );
        return response.data.result;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getFeatureFlags = async (): Promise<FeatureFlags> => {
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.get<FeatureFlagsResponse>(
            `${basePath}/model/features`
        );
        return response.data.result;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

export const getScenarioSolution = async (
    quarterId: string, combinedParams: ScenarioSolveRequest,
): Promise<ScenarioSolveResponse> => {
    const isStoredRequest = combinedParams.scenario !== undefined && combinedParams.param === undefined
        && !combinedParams.ifs && !combinedParams.save_solution;
    if (scenarioLockActive && !isStoredRequest) {
        throw new Error("Only the precomputed scenarios are available in this deployment");
    }
    try {
        const basePath: string = getBasePath("opt" as ApiTarget);
        const response = await axios.post<ScenarioSolveRawResponse>(
            `${basePath}/model/custom_result`, combinedParams, quarterParams(quarterId),
        );
        // solver couldn't produce a usable result (e.g. infeasible) — surface the termination
        // condition as the error message instead of returning a null result
        if (response.data.result === null) {
            throw new Error(response.data.status ?? "Solver returned no result");
        }
        return response.data as ScenarioSolveResponse;
    } catch (error) {
        throw new Error(getErrorMessage(error), {cause: error});
    }
}

