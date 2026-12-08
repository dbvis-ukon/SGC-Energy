import traceback

import psycopg

from app.api.outbound.database.db_connection import get_connection, DB_HOSTNAME, DB_PORT, DB_NAME, DB_USER
from app.api.outbound.database.db_queries import upsert_quarter, replace_run, insert_plots, verify_plots, \
    insert_buildings, verify_buildings, insert_street_network, verify_street_network, insert_grid_network, \
    verify_grid_network, insert_opt_data, verify_opt_data, insert_tabula_data, verify_tabula_data, \
    insert_boundary, verify_boundary
from app.local_logging import PRINT_RESET, PRINT_SUCC, PRINT_ERR, PRINT_INFO, PRINT_BOLD
from app.data_models.transport_types import CleanPlotDataTransportType, CleanBuildingDataTransportType, \
    ProcessingResponsePayload, GeoJSONGeometry
from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge, \
    BuildingToStreetNodeLookup
from app.processing.data_parsing.grid.grid_types.graph_types import GridNode, GridEdge, CableType
from app.processing.data_parsing.tabula.tabula_types import TabulaBuildingData

CHECK_QUARTER = "__roundtrip_check__"


def test_db_connection() -> bool:
    """Check that the DB is reachable and its schema is set up, before any roundtrip check."""
    db_url = f"{DB_HOSTNAME}:{DB_PORT}/{DB_NAME}"
    try:
        conn = get_connection()
        server_version = conn.info.server_version
        schema_row = conn.execute("SELECT value FROM schema_meta WHERE key = 'schema_version'").fetchone()
    except psycopg.OperationalError as e:
        traceback.print_exc()  # print the normal traceback first
        # RuntimeError instead of exit so the caller can still close properly,
        # but this message is the last thing that's printed
        raise RuntimeError(
            f"{PRINT_ERR}[DB-Connection] ❌ Cannot connect to database at {db_url} as '{DB_USER}', "
            f"error: \"psycopg.OperationalError: {e}\"\n\n\n{PRINT_RESET}"
            f"{PRINT_INFO}{PRINT_BOLD}Hint: Is the database container up and running correctly under {db_url}?"
            f"{PRINT_RESET}"
        ) from e
    except psycopg.errors.UndefinedTable as e:
        raise RuntimeError(
            f"{PRINT_ERR}[DB-Connection] ❌ Connected to {db_url}, but table 'schema_meta' is missing.\n\n\n{PRINT_RESET}"
            f"{PRINT_INFO}{PRINT_BOLD}Hint: Was the database initialized with schema.sql? "
            f"An old DB volume can keep a stale state - recreate the container and its volume.{PRINT_RESET}"
        ) from e

    schema_version = schema_row[0] if schema_row else "unknown"
    print(f"{PRINT_SUCC}[DB-Connection] ✅ Database at {db_url} responded "
          f"(Postgres {server_version // 10000}, schema v{schema_version}){PRINT_RESET}")
    return True


def check_backend_data_roundtrip(
        plots: list[CleanPlotDataTransportType],
        buildings: list[CleanBuildingDataTransportType],
        street_nodes: list[StreetNode],
        street_edges: list[StreetEdge],
        building_map: BuildingToStreetNodeLookup,
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge],
        cable_types: list[CableType],
        tabula_data: list[TabulaBuildingData],
        boundary: GeoJSONGeometry,
) -> None:
    with get_connection().transaction(force_rollback=True):  # never persist
        upsert_quarter(CHECK_QUARTER)
        run_id = replace_run(CHECK_QUARTER, "check_backend_data")

        insert_plots(run_id, plots)
        insert_buildings(run_id, buildings)
        insert_street_network(run_id, street_nodes, street_edges, building_map)
        insert_grid_network(run_id, grid_nodes, grid_edges, cable_types)
        insert_tabula_data(run_id, tabula_data)
        insert_boundary(run_id, boundary)

        verify_plots(run_id, plots)
        verify_buildings(run_id, buildings)
        verify_street_network(run_id, street_nodes, street_edges, building_map)
        verify_grid_network(run_id, grid_nodes, grid_edges, cable_types)
        verify_tabula_data(run_id, tabula_data)
        verify_boundary(run_id, boundary)


def check_optimization_data_roundtrip(
        processed_optimization_data: ProcessingResponsePayload
) -> None:
    with get_connection().transaction(force_rollback=True):  # never persist
        upsert_quarter(CHECK_QUARTER)
        run_id = replace_run(CHECK_QUARTER, "check_optimization_data")

        insert_opt_data(run_id, processed_optimization_data)

        verify_opt_data(run_id, processed_optimization_data)
