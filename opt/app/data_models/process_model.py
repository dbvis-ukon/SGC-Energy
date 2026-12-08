from typing import TypedDict, Literal

from app.data_models.input_grid_model import InputGridNetwork, CleanNetworkInput, CleanStreetNetwork
from app.data_models.output_models import CleanNetworkOutput
from app.data_models.retrofit_model import RetrofitRawCostFunction, InputHouseData, RetrofitData
from app.data_models.processing_types import ClusterRetrofitCostFunctionMap, MergedBuildingData

PrecomputedScenario = Literal["optimal", "hp", "dh", "mixed"]


class ProcessingResponsePayload(TypedDict):
    # scenario
    base_input_network: InputGridNetwork
    cluster_cost_functions: ClusterRetrofitCostFunctionMap
    source_to_transformer: dict[int, int]

    # retrofit
    retrofit_costs: list[RetrofitRawCostFunction]
    input_houses: list[InputHouseData]
    retrofit_measures_usual: list[RetrofitData]
    retrofit_measures_advanced: list[RetrofitData]

    # frontend specific
    merged_buildings: list[MergedBuildingData]
    clean_network_input: CleanNetworkInput
    clean_street_network: CleanStreetNetwork
    precomputed_solutions: dict[PrecomputedScenario, CleanNetworkOutput]
