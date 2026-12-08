from __future__ import annotations

import os
from datetime import datetime
from typing import TypedDict

from psycopg import Connection
from psycopg.pq import TransactionStatus
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import TypeAdapter

from app.api.outbound.database.db_connection import get_connection
from app.api.outbound.database.db_validate import assert_same
from app.data_models.transport_types import CleanPlotDataTransportType, CleanBuildingDataTransportType, \
    ProcessingResponsePayload, GeoJSONGeometry
from app.local_logging import PRINT_SUCC, PRINT_RESET
from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge, \
    BuildingToStreetNodeLookup
from app.processing.data_parsing.grid.grid_types.graph_types import CableType, GridNode, GridEdge
from app.processing.data_parsing.tabula.tabula_types import TabulaBuildingData

SEED_FORMAT = os.environ.get("SEED_FORMAT", "custom")


class RunInfo(TypedDict):
    run_id: int
    quarter_id: str
    pipeline_version: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Lookups
# ---------------------------------------------------------------------------
def get_run(quarter_id: str) -> RunInfo | None:
    """The stored run of a quarter, or None if the quarter has no data."""
    with get_connection().cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT run_id, quarter_id, pipeline_version, created_at "
            "FROM pipeline_run "
            "WHERE quarter_id = %s",
            (quarter_id,),
        )
        return cur.fetchone()  # type: ignore[return-value]


def is_up_to_date(quarter_id: str, pipeline_version: str) -> bool:
    """True if the quarter is already stored from these inputs and this pipeline version."""
    run = get_run(quarter_id)
    return (
            run is not None
            and run["pipeline_version"] == pipeline_version
    )


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------
def upsert_quarter(quarter_id: str, name: str | None = None) -> None:
    """Create the quarter if missing. A given name overwrites the stored one;
    name=None keeps whatever is stored."""
    get_connection().execute(
        "INSERT INTO quarter (quarter_id, name) VALUES (%s, %s) "
        "ON CONFLICT (quarter_id) DO UPDATE "
        "SET name = COALESCE(EXCLUDED.name, quarter.name)",
        (quarter_id, name),
    )


def replace_run(quarter_id: str, pipeline_version: str) -> int:
    """Delete the quarter's current run (cascading to its buildings and
    plots) and create a new, timestamped one. Returns the new run_id.
    Must be called inside a transaction."""
    conn = get_connection()
    _require_transaction(conn, "replace_run")
    conn.execute("DELETE FROM pipeline_run WHERE quarter_id = %s", (quarter_id,))
    row = conn.execute(
        "INSERT INTO pipeline_run (quarter_id, pipeline_version) "
        "VALUES (%s, %s) RETURNING run_id",
        (quarter_id, pipeline_version),
    ).fetchone()
    assert row is not None
    return row[0]


"""Insert (clean) data for a run. Must be called inside a transaction."""


def insert_plots(run_id: int, plots: list[CleanPlotDataTransportType]) -> None:
    conn = get_connection()
    _require_transaction(conn, "insert_plots")
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO plots (run_id, id, data) VALUES (%s, %s, %s)",
            [(run_id, p["id"], Jsonb(p)) for p in plots],
        )


def insert_buildings(run_id: int, buildings: list[CleanBuildingDataTransportType]) -> None:
    conn = get_connection()
    _require_transaction(conn, "insert_buildings")
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO buildings (run_id, id, data) VALUES (%s, %s, %s)",
            [(run_id, b["id"], Jsonb(b)) for b in buildings],
        )


def insert_street_network(
        run_id: int,
        street_nodes: list[StreetNode],
        street_edges: list[StreetEdge],
        building_map: BuildingToStreetNodeLookup
) -> None:
    conn = get_connection()
    _require_transaction(conn, "insert_street_network")
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO street_network (run_id, kind, id, data) VALUES (%s, %s, %s, %s)",
            [(run_id, "street_nodes", sn["node_id"], Jsonb(sn)) for sn in street_nodes],
        )
        cur.executemany(
            "INSERT INTO street_network (run_id, kind, id, data) VALUES (%s, %s, %s, %s)",
            [(run_id, "street_edges", se["edge_id"], Jsonb(se)) for se in street_edges],
        )
        # There is no proper id to use here, so we just stuff it all under a single id (You shouldn't match in DB anyway)
        # otherwise we would need another table and the DB is mainly for storage, validation happens here in Python
        cur.execute(
            "INSERT INTO street_network (run_id, kind, id, data) VALUES (%s, %s, %s, %s)",
            (run_id, "building_map", 0, Jsonb(building_map)),
        )


def insert_grid_network(
        run_id: int,
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge],
        cable_types: list[CableType],
) -> None:
    conn = get_connection()
    _require_transaction(conn, "insert_grid_network")
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO grid_network (run_id, kind, id, data) VALUES (%s, %s, %s, %s)",
            [(run_id, "grid_nodes", gn["node_id"], Jsonb(gn)) for gn in grid_nodes],
        )
        cur.executemany(
            "INSERT INTO grid_network (run_id, kind, id, data) VALUES (%s, %s, %s, %s)",
            [(run_id, "grid_edges", ge["edge_id"], Jsonb(ge)) for ge in grid_edges],
        )
        cur.executemany(
            "INSERT INTO grid_network (run_id, kind, id, data) VALUES (%s, %s, %s, %s)",
            [(run_id, "cables", ge["cable_id"], Jsonb(ge)) for ge in cable_types],
        )


def insert_tabula_data(run_id: int, tabula_data: list[TabulaBuildingData]) -> None:
    conn = get_connection()
    _require_transaction(conn, "insert_tabula_data")
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO tabula (run_id, id, data) VALUES (%s, %s, %s)",
            [(run_id, t["id"], Jsonb(t)) for t in tabula_data],
        )


def insert_boundary(run_id: int, boundary: GeoJSONGeometry) -> None:
    """The quarter's outline as WGS84 GeoJSON, shown in the frontend's quarter overview."""
    conn = get_connection()
    _require_transaction(conn, "insert_boundary")
    conn.execute(
        "INSERT INTO quarter_boundary (run_id, geometry) VALUES (%s, %s)",
        (run_id, Jsonb(boundary)),
    )


def insert_opt_data(run_id: int, opt_data: ProcessingResponsePayload) -> None:
    conn = get_connection()
    _require_transaction(conn, "insert_opt_data")
    with conn.cursor() as cur:
        # There is no proper id to use here, so we just stuff it all under a single id
        cur.execute(
            "INSERT INTO optimization (run_id, kind, data) VALUES (%s, %s, %s)",
            (run_id, "default", Jsonb(opt_data)),
        )


"""Read the run's data back, we don't care about order since DB doesn't preserve, so we return a dict"""


def extract_plots(run_id: int) -> dict[int, CleanPlotDataTransportType]:
    rows = get_connection().execute(
        "SELECT id, data FROM plots "
        "WHERE run_id = %s",
        (run_id,)
    ).fetchall()

    # plots_adapter = TypeAdapter(list[CleanPlotDataTransportType])
    # plots = plots_adapter.validate_python([r[0] for r in rows])

    return dict(rows)  # now has the shape {[id: int]: plot}


def extract_buildings(run_id: int) -> dict[int, CleanBuildingDataTransportType]:
    rows = get_connection().execute(
        "SELECT id, data FROM buildings "
        "WHERE run_id = %s",
        (run_id,)
    ).fetchall()

    return dict(rows)


def extract_street_nodes(run_id: int) -> dict[int, StreetNode]:
    rows = get_connection().execute(
        "SELECT id, data FROM street_network "
        "WHERE run_id = %s AND kind = %s",
        (run_id, "street_nodes")
    ).fetchall()

    return dict(rows)


def extract_street_edges(run_id: int) -> dict[int, StreetEdge]:
    rows = get_connection().execute(
        "SELECT id, data FROM street_network "
        "WHERE run_id = %s AND kind = %s",
        (run_id, "street_edges")
    ).fetchall()

    return dict(rows)


def extract_building_map(run_id: int) -> BuildingToStreetNodeLookup:
    row = get_connection().execute(
        "SELECT data FROM street_network "
        "WHERE run_id = %s AND kind = %s AND id = %s",
        (run_id, "building_map", 0)  # always id 0, see insert above
    ).fetchone()

    # print(type(row), len(row))
    # print(type(row[0]), len(row[0]))

    lookup_adapter = TypeAdapter(BuildingToStreetNodeLookup)
    new_lookup = lookup_adapter.validate_python(row[0])  # DB returns tuples from SELECT, so we extract here properly

    return new_lookup


def extract_grid_nodes(run_id: int) -> dict[int, GridNode]:
    rows = get_connection().execute(
        "SELECT id, data FROM grid_network "
        "WHERE run_id = %s AND kind = %s",
        (run_id, "grid_nodes")
    ).fetchall()

    return dict(rows)


def extract_grid_edges(run_id: int) -> dict[int, GridEdge]:
    rows = get_connection().execute(
        "SELECT id, data FROM grid_network "
        "WHERE run_id = %s AND kind = %s",
        (run_id, "grid_edges")
    ).fetchall()

    return dict(rows)


def extract_cable_types(run_id: int) -> dict[int, CableType]:
    rows = get_connection().execute(
        "SELECT id, data FROM grid_network "
        "WHERE run_id = %s AND kind = %s",
        (run_id, "cables")
    ).fetchall()

    return dict(rows)


def extract_tabula_data(run_id: int) -> dict[int, TabulaBuildingData]:
    rows = get_connection().execute(
        "SELECT id, data FROM tabula "
        "WHERE run_id = %s",
        (run_id,)
    ).fetchall()

    return dict(rows)


def extract_boundary(run_id: int) -> GeoJSONGeometry | None:
    row = get_connection().execute(
        "SELECT geometry FROM quarter_boundary "
        "WHERE run_id = %s",
        (run_id,)
    ).fetchone()
    return row[0] if row else None


def extract_opt_data(run_id: int) -> ProcessingResponsePayload:
    row = get_connection().execute(
        "SELECT data FROM optimization "
        "WHERE run_id = %s AND kind = %s",
        (run_id, "default")
    ).fetchone()

    # print(type(row), len(row))
    # print(type(row[0]), len(row[0]))

    opt_data_adapter = TypeAdapter(ProcessingResponsePayload)
    new_opt_data = opt_data_adapter.validate_python(
        row[0])  # DB returns tuples from SELECT, so we extract here properly

    return new_opt_data


"""Read the run's data back and compare strictly; raises RoundTripError. Inside the storing transaction this sees the uncommitted rows."""


def verify_plots(run_id: int, plots: list[CleanPlotDataTransportType]) -> None:
    plot_dict = extract_plots(run_id)
    assert_same({p["id"]: p for p in plots}, plot_dict, "plots")


def verify_buildings(run_id: int, buildings: list[CleanBuildingDataTransportType]) -> None:
    building_dict = extract_buildings(run_id)
    assert_same({b["id"]: b for b in buildings}, building_dict, "buildings")


def verify_street_nodes(run_id: int, street_nodes: list[StreetNode]) -> None:
    street_node_dict = extract_street_nodes(run_id)
    assert_same({sn["node_id"]: sn for sn in street_nodes}, street_node_dict, "street_nodes")


def verify_street_edges(run_id: int, street_edges: list[StreetEdge]) -> None:
    street_edges_dict = extract_street_edges(run_id)
    assert_same({se["edge_id"]: se for se in street_edges}, street_edges_dict, "street_edges")


def verify_building_map(run_id: int, building_map: BuildingToStreetNodeLookup) -> None:
    lookup_dict = extract_building_map(run_id)
    assert_same(building_map, lookup_dict, "entries of building_map")


def verify_street_network(
        run_id: int,
        street_nodes: list[StreetNode],
        street_edges: list[StreetEdge],
        building_map: BuildingToStreetNodeLookup
) -> None:
    verify_street_nodes(run_id, street_nodes)
    verify_street_edges(run_id, street_edges)
    verify_building_map(run_id, building_map)


def verify_grid_nodes(run_id: int, grid_nodes: list[GridNode]) -> None:
    grid_node_dict = extract_grid_nodes(run_id)
    assert_same({sn["node_id"]: sn for sn in grid_nodes}, grid_node_dict, "grid_nodes")


def verify_grid_edges(run_id: int, grid_edges: list[GridEdge]) -> None:
    grid_edges_dict = extract_grid_edges(run_id)
    assert_same({se["edge_id"]: se for se in grid_edges}, grid_edges_dict, "grid_edges")


def verify_cable_types(run_id: int, cable_types: list[CableType]) -> None:
    cable_types_dict = extract_cable_types(run_id)
    assert_same({se["cable_id"]: se for se in cable_types}, cable_types_dict, "cable_types")


def verify_grid_network(
        run_id: int,
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge],
        cable_types: list[CableType]
) -> None:
    verify_grid_nodes(run_id, grid_nodes)
    verify_grid_edges(run_id, grid_edges)
    verify_cable_types(run_id, cable_types)


def verify_tabula_data(run_id: int, tabula_data: list[TabulaBuildingData]) -> None:
    tabula_dict = extract_tabula_data(run_id)
    assert_same({t["id"]: t for t in tabula_data}, tabula_dict, "tabula_data")


def verify_boundary(run_id: int, boundary: GeoJSONGeometry) -> None:
    assert_same(boundary, extract_boundary(run_id), "boundary")


def verify_opt_data(run_id: int, opt_data: ProcessingResponsePayload) -> None:
    fetched_opt_data = extract_opt_data(run_id)
    assert_same(fetched_opt_data, opt_data, "fields in opt_data")


def create_seed_dump(dump_format: str = SEED_FORMAT) -> str:
    """Let the DB container write its seed dump. Must be called after COMMIT.
    Returns the file name of the dump."""
    row = get_connection().execute("SELECT create_seed_dump(%s)", (dump_format,)).fetchone()
    assert row is not None
    return row[0]


# ---------------------------------------------------------------------------
# Final storage
# ---------------------------------------------------------------------------
def store_quarter_data(
        quarter_id: str,
        pipeline_version: str,
        plots: list[CleanPlotDataTransportType],
        buildings: list[CleanBuildingDataTransportType],
        street_nodes: list[StreetNode],
        street_edges: list[StreetEdge],
        building_map: BuildingToStreetNodeLookup,
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge],
        cable_types: list[CableType],
        tabula_data: list[TabulaBuildingData],
        processed_optimization_data: ProcessingResponsePayload,
        boundary: GeoJSONGeometry,
        name: str | None = None,
        dump: bool = True,
        dump_format: str = SEED_FORMAT
) -> int:
    """Store a quarter's results, replacing its previous run. Returns the new run_id."""
    conn = get_connection()
    with conn.transaction():
        upsert_quarter(quarter_id, name)
        run_id = replace_run(quarter_id, pipeline_version)

        insert_plots(run_id, plots)
        insert_buildings(run_id, buildings)
        insert_street_network(run_id, street_nodes, street_edges, building_map)
        insert_grid_network(run_id, grid_nodes, grid_edges, cable_types)
        insert_tabula_data(run_id, tabula_data)
        insert_opt_data(run_id, processed_optimization_data)
        insert_boundary(run_id, boundary)

    if dump:
        seed = create_seed_dump(dump_format)
        print(
            f"{PRINT_SUCC}[Dump Creation] OK: quarter {quarter_id}: run {run_id}, seed: {seed}{PRINT_RESET}")
    return run_id


def _require_transaction(conn: Connection, func: str) -> None:
    if conn.info.transaction_status != TransactionStatus.INTRANS:
        raise RuntimeError(
            f"{func}() must run inside 'with get_connection().transaction():' - "
            "on its own it would commit a quarter with missing data"
        )
