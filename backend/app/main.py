import asyncio
import logging
import sys
from typing import cast

from app.api.outbound.database.db_queries import store_quarter_data, create_seed_dump, is_up_to_date
from app.api.outbound.database.db_test import check_backend_data_roundtrip, check_optimization_data_roundtrip, \
    test_db_connection
from app.api.outbound.optimization.client import close_client
from app.api.outbound.optimization.demo_requests import test_optimization_connection
from app.api.outbound.optimization.procesing_requests import ProcessDataRequestPayload, get_processed_optimization_data
from app.data_models.transport_types import CleanPlotDataTransportType, CleanBuildingDataTransportType, \
    GridNetworkPayload, SimpleStreetPayload, CleanedPlotDataPayload, ProcessingResponsePayload, TabulaPayload,     GeoJSONGeometry
from app.local_logging import PRINT_SUCC, PRINT_RESET, PRINT_BOLD, PRINT_INFO
from app.processing.caching.cache_helper import write_cached_files
from app.processing.data_graph_simplification.simple_street_types import StreetNode
from app.processing.data_parsing.boundary.boundary_types import BaseBoundaryType
from app.processing.data_parsing.grid.grid_types.graph_types import GridNode
from app.processing.geo_helper import LOCALIZED_CRS, WGS84_CRS
from app.processing.geo_helper.geometry_helper import make_transformer, transform_clean_plot_geom_for_transport, \
    transform_clean_buildings_for_transport, transform_node_coord_for_transport, geometry_for_transport
from app.processing.store.data_store import get_data_store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-7s [%(threadName)s] %(name)s: %(message)s",
    stream=sys.stdout,
    force=True,  # replace any handler something else installed earlier
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

OPT_REQUEST_PAYLOAD_FILE_NAME = "opt_request_payload"
SEED_DUMP_FORMAT = "custom"

# Stored with every run. A quarter stored with a different version counts as outdated and is rerun,
# so bump this when the pipeline logic changes in a way that should refresh every quarter.
PIPELINE_VERSION = "1.0"

# True: recompute and replace every quarter in quarter_lookup.
# False: skip quarters already stored with PIPELINE_VERSION, only run new or outdated ones.
FULL_RERUN = True


async def run_all_quarters(quarter_lookup: list[BaseBoundaryType], full_rerun: bool = FULL_RERUN):
    try:
        if full_rerun:
            print(f"[Main] Full rerun: processing all {len(quarter_lookup)} quarter(s)")
            quarters_to_run = quarter_lookup
        else:
            print(f"[Main] Test connection to Database container to check stored quarters...")
            test_db_connection()

            quarters_to_run = []
            for quarter in quarter_lookup:
                if is_up_to_date(quarter["name"], PIPELINE_VERSION):
                    print(f"{PRINT_INFO}[Main] Skipping '{quarter["name"]}': "
                          f"already stored with pipeline version {PIPELINE_VERSION}{PRINT_RESET}")
                else:
                    quarters_to_run.append(quarter)
            print(f"[Main] Processing {len(quarters_to_run)} of {len(quarter_lookup)} quarter(s): "
                  f"{[q["name"] for q in quarters_to_run]}")

        for quarter in quarters_to_run:
            await quarter_pipeline(quarter)

        if not quarters_to_run:
            print(f"{PRINT_SUCC}[Main] Nothing to do, all quarters are up to date. Seed dump left as is.{PRINT_RESET}")
            return

        # One seed dump once every quarter is stored. If a quarter fails, the ones
        # before it are already committed to the DB, only the dump is not refreshed.
        # The dump always contains the whole DB, i.e. skipped quarters as well.
        print(f"[Main] {len(quarters_to_run)} quarter(s) stored, creating seed dump...")
        seed = create_seed_dump(SEED_DUMP_FORMAT)
        print(f"{PRINT_SUCC}[Dump Creation] OK: seed: {seed}{PRINT_RESET}")
    finally:
        await close_client()


async def quarter_pipeline(curr_quarter: BaseBoundaryType) -> None:
    print(f"[Main] Running Pipeline for '{curr_quarter["name"]}'...")

    # load data store and thereby run the pipeline
    data_store = get_data_store()
    data_store.load_all(curr_quarter)

    print(f"[Main] Transforming data structures for transport... ")

    curr_transformer = make_transformer(LOCALIZED_CRS, WGS84_CRS)

    cleaned_plot_data_transport: list[CleanPlotDataTransportType] = [
        transform_clean_plot_geom_for_transport(cp, curr_transformer) for cp in data_store.clean_plot_data
    ]
    cleaned_building_data_transport: list[CleanBuildingDataTransportType] = [
        transform_clean_buildings_for_transport(cb, curr_transformer) for cb in data_store.clean_building_data
    ]

    clean_grid_nodes: list[GridNode] = [
        cast(GridNode, transform_node_coord_for_transport(gn, curr_transformer)) for gn in data_store.grid_nodes
    ]

    clean_street_nodes: list[StreetNode] = [
        cast(StreetNode, transform_node_coord_for_transport(sn, curr_transformer)) for sn in
        data_store.simple_street_nodes
    ]

    # outline of the quarter for the frontend's quarter overview
    boundary_transport: GeoJSONGeometry = geometry_for_transport(data_store.boundary["geometry"], curr_transformer)

    print(f"[Main] Test connection to Database container...")
    test_db_connection()

    print(f"[Main] Test write backend data to DB and verify...")
    check_backend_data_roundtrip(
        cleaned_plot_data_transport,
        cleaned_building_data_transport,
        clean_street_nodes,
        data_store.simple_street_edges,
        data_store.clean_building_to_simple_street_node,
        clean_grid_nodes,
        data_store.grid_edges,
        data_store.grid_cable_types,
        data_store.tabula_data,
        boundary_transport,
    )

    print(f"[Main] Test connection to Optimization container...")

    await test_optimization_connection()

    # preparing data transfer
    cleaned_plot_data: CleanedPlotDataPayload = {
        "plots": cleaned_plot_data_transport,
        "buildings": cleaned_building_data_transport,
    }
    street_network_data: SimpleStreetPayload = {
        "nodes": clean_street_nodes,
        "edges": data_store.simple_street_edges,
        "map": data_store.clean_building_to_simple_street_node,
    }
    grid_network_data: GridNetworkPayload = {
        "nodes": clean_grid_nodes,
        "edges": data_store.grid_edges,
        "cables": data_store.grid_cable_types
    }
    tabula_data: TabulaPayload = {
        "buildings": data_store.tabula_data,
    }

    request_payload = ProcessDataRequestPayload(
        cleaned_plot_data=cleaned_plot_data,
        street_network_data=street_network_data,
        grid_network_data=grid_network_data,
        tabula_data=tabula_data,
    )

    # dev dump so opt can be debugged without a successful full pipeline run
    write_cached_files({OPT_REQUEST_PAYLOAD_FILE_NAME: request_payload}, json_compress=True)

    print(f"[Main] Request further processing from Optimization pipeline...")

    # print(cleaned_plot_data["buildings"][219])

    # continue processing in OPT and receiving storing answer from here to DB
    processed_optimization_data: ProcessingResponsePayload = await get_processed_optimization_data(request_payload)

    # print(processed_optimization_data["base_input_network"])

    print(f"[Main] Test write optimization data to DB and verify...")
    check_optimization_data_roundtrip(
        processed_optimization_data
    )

    print(f"[Main] Upload quarter data to Database...")
    store_quarter_data(
        curr_quarter["name"],
        PIPELINE_VERSION,
        cleaned_plot_data_transport,
        cleaned_building_data_transport,
        clean_street_nodes,
        data_store.simple_street_edges,
        data_store.clean_building_to_simple_street_node,
        clean_grid_nodes,
        data_store.grid_edges,
        data_store.grid_cable_types,
        data_store.tabula_data,
        processed_optimization_data,
        boundary_transport,
        name=curr_quarter.get("title"),  # display name in the frontend, the quarter id when missing
        dump=False,  # dumped once after all quarters, see run_all_quarters
    )

    print(f"{PRINT_BOLD}{PRINT_SUCC}[Main] Done!{PRINT_RESET}")


def main():
    print("[Main] Starting Backend Pipeline...")

    quarter_lookup: list[BaseBoundaryType] = [
        # name = quarter id in the DB, title (optional) = display name in the frontend's quarter overview
        {"name": "Stadelhofen_Custom", "idents": [], "title": "Stadelhofen"},
        {"name": "0102", "idents": ["0102"]},
        {"name": "0103", "idents": ["0103"]},

        # testing merging and larger quarters
        # {"name": "Stadelhofen_wide", "idents": ["0102", "0103"]},
        # {"name": "Altstadt?", "idents": ["0101", "0102", "0103"]},
    ]

    asyncio.run(run_all_quarters(quarter_lookup))


# probably redundant but we want to keep time
if __name__ == "__main__":
    import time

    DEBUG_FLAG = True

    start = time.time()
    main()

    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
