from __future__ import annotations

from datetime import datetime
from typing import TypedDict

from psycopg.rows import dict_row
from pydantic import TypeAdapter

from app.api.outbound.database.db_connection import get_connection
from app.data_models.back_end_model_data import CleanPlotData, CleanBuildingData, SimpleStreetNode, SimpleStreetEdge, \
    BuildingToStreetNodeLookup, GridNode, GridEdge, CableType, BackendTabulaBuildingData
from app.data_models.process_model import ProcessingResponsePayload


class RunInfo(TypedDict):
    run_id: int
    quarter_id: str
    pipeline_version: str
    created_at: datetime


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


class QuarterInfo(TypedDict):
    quarter_id: str
    name: str | None  # display name, None -> use the quarter_id
    boundary: dict | None  # GeoJSON Polygon/MultiPolygon in WGS84, None for runs stored before schema v3
    has_opt_data: bool  # the run has stored opt data, i.e. the quarter can be served


def list_quarters() -> list[QuarterInfo]:
    """All quarters with stored data, ordered by id. The roundtrip check quarters never commit, so they don't show."""
    with get_connection().cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT q.quarter_id, q.name, b.geometry AS boundary, "
            "EXISTS (SELECT 1 FROM optimization o WHERE o.run_id = r.run_id) AS has_opt_data "
            "FROM quarter q "
            "JOIN pipeline_run r ON r.quarter_id = q.quarter_id "
            "LEFT JOIN quarter_boundary b ON b.run_id = r.run_id "
            "ORDER BY q.quarter_id"
        )
        return cur.fetchall()  # type: ignore[return-value]


"""Read the run's data back, we don't care about order since DB doesn't preserve, so we return a dict"""


def extract_plots(run_id: int) -> dict[int, CleanPlotData]:
    rows = get_connection().execute(
        "SELECT id, data FROM plots "
        "WHERE run_id = %s",
        (run_id,)
    ).fetchall()

    return dict(rows)  # now has the shape {[id: int]: plot}


def extract_buildings(run_id: int) -> dict[int, CleanBuildingData]:
    rows = get_connection().execute(
        "SELECT id, data FROM buildings "
        "WHERE run_id = %s",
        (run_id,)
    ).fetchall()

    return dict(rows)


def extract_street_nodes(run_id: int) -> dict[int, SimpleStreetNode]:
    rows = get_connection().execute(
        "SELECT id, data FROM street_network "
        "WHERE run_id = %s AND kind = %s",
        (run_id, "street_nodes")
    ).fetchall()

    return dict(rows)


def extract_street_edges(run_id: int) -> dict[int, SimpleStreetEdge]:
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


def extract_tabula_data(run_id: int) -> dict[int, BackendTabulaBuildingData]:
    rows = get_connection().execute(
        "SELECT id, data FROM tabula "
        "WHERE run_id = %s",
        (run_id,)
    ).fetchall()

    return dict(rows)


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
