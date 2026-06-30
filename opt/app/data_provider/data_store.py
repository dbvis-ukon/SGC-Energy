import asyncio
from typing import Optional

import anyio

from app.api.clients.model_data_requests import get_backend_clean_data, get_backend_grid_data
from app.data_models.back_end_model_data import CleanPlotData, CleanBuildingData, BackendCleanedPlotDataPayload, \
    BackendGridNetworkPayload, CableTypeLookup
from app.data_models.input_grid_model import InputGridNetwork
from app.data_models.retrofit_model import InputHouseData, RetrofitData, RetrofitRawCostFunction, RetrofitCostsUserParameters
from app.data_provider.processing.grid_network.grid_processing import process_grid
from app.data_provider.processing.retrofit_default_data_parsing.prepare_retrofit_data import load_input_retrofit_model
from app.data_provider.processing.processing_types import TabulaHouses, MergedBuildingData, ClusterType, ClusterRetrofitCostFunctionMap
from app.local_logging import PRINT_SUCC, PRINT_RESET
from app.opt_solver.retrofit_math_model.retrofit_main import calculate_single_retrofit_measure, load_all_retrofit_costs
from app.data_provider.processing.retrofit_default_data_parsing.tabula_parser import load_tabula_houses
from app.opt_solver.retrofit_math_model.parameter_values.default_param_retrofit import DEFAULT_USER_PARAMETERS


class DataStore:
    def __init__(self):
        # Mirroring back end
        self.cable_lookup: CableTypeLookup = {}

        self.clean_plot_data: list[CleanPlotData] = []
        self.clean_building_data: list[CleanBuildingData] = []

        self.base_input_network: Optional[InputGridNetwork] = None
        self.clusters: Optional[ClusterType] = None
        self.cluster_cost_functions: Optional[ClusterRetrofitCostFunctionMap] = None
        self.source_to_transformer: dict[int, int] = {}

        self.merged_buildings: list[MergedBuildingData] = []
        self.retrofit_measures_usual: list[RetrofitData] = []
        self.retrofit_measures_advanced: list[RetrofitData] = []
        self.input_houses: list[InputHouseData] = []
        self.retrofit_costs: list[RetrofitRawCostFunction] = []

        self.tabula_houses: TabulaHouses | None = None
        self.tabula_measures_usual: TabulaHouses | None = None
        self.tabula_measures_advanced: TabulaHouses | None = None

        self.retrofit_costs_user_parameters: RetrofitCostsUserParameters = DEFAULT_USER_PARAMETERS

        # semaphore to prevent double execution and race conditions
        self._loaded = False
        self._lock = asyncio.Lock()

    async def load_all_async(self, force: bool = False) -> None:
        print("[DataStore] no data to load")
        # async with (self._lock):
        #     if self._loaded and not force:
        #         return
        #
        #     # I/O-bound: await backend transfer
        #     grid_network_data: BackendGridNetworkPayload = await get_backend_grid_data()
        #     cleaned_plot_data: BackendCleanedPlotDataPayload = await get_backend_clean_data()
        #
        #     # parse and process backend data
        #     self.cable_lookup = {cable["cable_id"]: cable for cable in grid_network_data["cables"]} # create lookup
        #     self.clean_plot_data, self.clean_building_data = cleaned_plot_data["plots"], cleaned_plot_data["buildings"]
        #
        #     # build default tabula houses
        #     self.tabula_houses, self.tabula_measures_usual, self.tabula_measures_advanced = load_tabula_houses()
        #
        #     # build individual buildings
        #     self.input_houses, self.retrofit_measures_usual, self.retrofit_measures_advanced, self.merged_buildings = load_input_retrofit_model(
        #         cleaned_plot_data,
        #         self.tabula_houses,
        #         self.tabula_measures_usual,
        #         self.tabula_measures_advanced,
        #     )
        #
        #     # compute retrofit costs before grid processing (needed for energy aggregation)
        #     self.retrofit_costs = load_all_retrofit_costs(self.input_houses, self.retrofit_measures_advanced)
        #
        #     # build network for optimization
        #     self.base_input_network, self.clusters, self.cluster_cost_functions, self.source_to_transformer = process_grid(
        #         grid_network_data["nodes"],
        #         grid_network_data["edges"],
        #         self.cable_lookup,
        #         self.clean_plot_data,
        #         self.retrofit_costs,
        #         self.merged_buildings,
        #         self.input_houses,
        #     )
        #
        #
        #
        #     # set finished-flag
        #     self._loaded = True
        #     print(f"{PRINT_SUCC}[DataStore] Done loading data{PRINT_RESET}")

    def load_all(self) -> None:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            anyio.run(self.load_all_async)
        else:
            raise RuntimeError("load_all() called inside a running event loop. Use: await load_all_async(...).")



# Hidden singleton instance
_data_store_instance: Optional[DataStore] = None


# Global Accessor, so we guarantee the singleton behavior for the store
def get_data_store() -> DataStore:
    global _data_store_instance
    if _data_store_instance is None:
        print("[DataStore] Creating Instance")
        _data_store_instance = DataStore()
    return _data_store_instance


if __name__ == "__main__":
    import time

    DEBUG_FLAG = True


    start = time.time()
    data_store = get_data_store()
    data_store.load_all()

    building_id  = 472
    list_id = [house.id for house in data_store.input_houses].index(building_id)

    # for house in data_store.input_houses:
    #     print(house.id, house.name)
    
    costs_house = calculate_single_retrofit_measure(data_store.input_houses[list_id], data_store.retrofit_measures_advanced[list_id], print_fig=False)
    costs_MFH_B = calculate_single_retrofit_measure(data_store.tabula_houses.building_size.MFH.B, data_store.tabula_measures_advanced.building_size.MFH.B, print_fig=False)
    #print(data_store.test)
    #print("[Dev] Finished loading DataStore")

    # with pd.option_context(
    #         'display.max_rows', None,  # show all rows
    #         'display.max_columns', None,  # show all columns
    #         'display.max_colwidth', None,  # show full column contents
    #         'display.expand_frame_repr', False  # prevent line wrapping
    # ):
    #     for row in data.items():
    #         print(row)

    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
