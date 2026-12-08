import threading
from collections import OrderedDict
from typing import Optional

from pydantic import ValidationError

from app.api.outbound.database.db_queries import get_run, extract_opt_data, extract_tabula_data, list_quarters
from app.data_models.back_end_model_data import BackendTabulaPayload
from app.data_models.input_grid_model import InputGridNetwork, CleanNetworkInput, CleanStreetNetwork
from app.data_models.output_models import CleanNetworkOutput
from app.data_models.process_model import ProcessingResponsePayload, PrecomputedScenario
from app.data_models.retrofit_model import InputHouseData, RetrofitData, RetrofitCostsUserParameters, \
    RetrofitRawCostFunction
from app.data_models.processing_types import MergedBuildingData, ClusterRetrofitCostFunctionMap, TabulaHouses
from app.local_logging import PRINT_SUCC, PRINT_RESET
from app.constants.retrofit_defaults import DEFAULT_USER_PARAMETERS
from app.processing.retrofit.tabula_house_builder import build_tabula_houses

# Quarter the frontend starts on and the debug scripts load (get_data_store); first stored quarter if missing
DEFAULT_QUARTER = "Stadelhofen_Custom"

# Quarters kept in memory per worker process, the least recently used one is dropped beyond this.
# Each stored quarter is ~3 MB compressed in the DB and several times that as Python objects.
MAX_LOADED_QUARTERS = 4


class QuarterNotAvailableError(Exception):
    """The quarter has no stored run, or its stored opt data doesn't match the current models (rerun the backend)."""


def resolve_default_quarter() -> str | None:
    """DEFAULT_QUARTER if stored, otherwise the first stored quarter with opt data, None if there is none."""
    quarters = [q for q in list_quarters() if q["has_opt_data"]]
    if any(q["quarter_id"] == DEFAULT_QUARTER for q in quarters):
        return DEFAULT_QUARTER
    return quarters[0]["quarter_id"] if quarters else None


# TODO(retrofit calculator): the retrofit data (input_houses, retrofit measures, merged_buildings) is stored per
#  quarter by the backend pipeline, so overlapping quarters contain the same building twice, possibly with different
#  ids and results. The frontend therefore shows the retrofit calculator for one quarter at a time (with a quarter
#  switch). A proper fix needs quarter independent building data, i.e. a rework of how the retrofit data is computed,
#  stored and loaded here.
class DataStore:
    """All data opt serves for one quarter, loaded from that quarter's stored run."""

    def __init__(self, quarter_id: str):
        self.quarter_id: str = quarter_id

        self.base_input_network: Optional[InputGridNetwork] = None
        self.cluster_cost_functions: Optional[ClusterRetrofitCostFunctionMap] = None
        self.source_to_transformer: dict[int, int] = {}

        self.clean_network_input: Optional[CleanNetworkInput] = None
        self.clean_street_network: Optional[CleanStreetNetwork] = None

        self.merged_buildings: list[MergedBuildingData] = []
        self.retrofit_measures_usual: list[RetrofitData] = []
        self.retrofit_measures_advanced: list[RetrofitData] = []
        self.input_houses: list[InputHouseData] = []
        self.retrofit_costs: list[RetrofitRawCostFunction] = []

        self.tabula_houses: Optional[TabulaHouses] = None
        self.tabula_measures_usual: Optional[TabulaHouses] = None
        self.tabula_measures_advanced: Optional[TabulaHouses] = None

        # defaults, the same for every quarter
        self.retrofit_costs_user_parameters: RetrofitCostsUserParameters = DEFAULT_USER_PARAMETERS

        self.precomputed_solutions: dict[PrecomputedScenario, CleanNetworkOutput] = {}

        self._loaded = False

    def load_all(self) -> None:
        """Load the quarter's stored run. Raises QuarterNotAvailableError if it can't be served."""
        if self._loaded:
            return

        run_info = get_run(self.quarter_id)
        if run_info is None:
            raise QuarterNotAvailableError(f"Quarter '{self.quarter_id}' has no stored run, run the backend pipeline")
        curr_run_id = run_info["run_id"]
        print(f"[DataStore] Loading quarter '{self.quarter_id}' (run {curr_run_id})...")

        try:
            db_data: ProcessingResponsePayload = extract_opt_data(curr_run_id)
        except (ValidationError, TypeError) as e:
            raise QuarterNotAvailableError(
                f"Stored run {curr_run_id} of quarter '{self.quarter_id}' is invalid or outdated "
                f"({e.__class__.__name__}), rerun the backend pipeline") from e

        self.base_input_network = db_data["base_input_network"]
        self.cluster_cost_functions = db_data["cluster_cost_functions"]
        self.source_to_transformer = db_data["source_to_transformer"]

        self.clean_network_input = db_data["clean_network_input"]
        self.clean_street_network = db_data["clean_street_network"]

        self.merged_buildings = db_data["merged_buildings"]
        self.retrofit_measures_usual = db_data["retrofit_measures_usual"]
        self.retrofit_measures_advanced = db_data["retrofit_measures_advanced"]
        self.input_houses = db_data["input_houses"]
        self.retrofit_costs = db_data["retrofit_costs"]

        tabula_data: BackendTabulaPayload = {"buildings": list(extract_tabula_data(curr_run_id).values())}
        self.tabula_houses, self.tabula_measures_usual, self.tabula_measures_advanced = \
            build_tabula_houses(tabula_data)

        self.precomputed_solutions = db_data["precomputed_solutions"]

        self._loaded = True
        print(f"{PRINT_SUCC}[DataStore] Done loading quarter '{self.quarter_id}'{PRINT_RESET}")


# ── per-quarter cache ────────────────────────────────────────────────────
# Routes run in FastAPI's thread pool, so access is guarded by thread locks: one registry lock for the cache itself
# and one lock per quarter, so two requests for the same quarter load it once and other quarters aren't blocked.
_stores: "OrderedDict[str, DataStore]" = OrderedDict()
_quarter_locks: dict[str, threading.Lock] = {}
_registry_lock = threading.Lock()


def get_quarter_store(quarter_id: str) -> DataStore:
    """The loaded store of a quarter, loading it on first use. Raises QuarterNotAvailableError."""
    with _registry_lock:
        store = _stores.get(quarter_id)
        if store is not None:
            _stores.move_to_end(quarter_id)
            return store
        quarter_lock = _quarter_locks.setdefault(quarter_id, threading.Lock())

    with quarter_lock:
        with _registry_lock:  # another request may have finished loading while we waited
            store = _stores.get(quarter_id)
        if store is not None:
            return store

        store = DataStore(quarter_id)
        store.load_all()  # outside the registry lock, loading takes a while

        with _registry_lock:
            _stores[quarter_id] = store
            while len(_stores) > MAX_LOADED_QUARTERS:
                dropped_id, _ = _stores.popitem(last=False)
                print(f"[DataStore] Dropped quarter '{dropped_id}' from memory")
        return store


def preload_default_quarter() -> None:
    """Load the default quarter at startup, so the first request doesn't wait. Never raises."""
    quarter_id = resolve_default_quarter()
    if quarter_id is None:
        print("[DataStore] No quarter with opt data stored in the DB, run the backend pipeline")
        return
    try:
        get_quarter_store(quarter_id)
    except QuarterNotAvailableError as e:
        print(f"[DataStore] Preloading '{quarter_id}' failed: {e}")


def get_data_store() -> DataStore:
    """The default quarter's store, for local debug scripts. Routes use get_quarter_store with the requested quarter."""
    quarter_id = resolve_default_quarter()
    if quarter_id is None:
        raise QuarterNotAvailableError("No quarter with opt data stored in the DB, run the backend pipeline")
    return get_quarter_store(quarter_id)
