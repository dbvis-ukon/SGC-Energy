from fastapi import HTTPException, Query

from app.data_provider.data_store import DataStore, get_quarter_store, QuarterNotAvailableError


def quarter_store(quarter_id: str = Query(..., description="Quarter id as listed by /model/quarters")) -> DataStore:
    """FastAPI dependency for every quarter-bound route: the loaded store of the requested quarter.
    Sync on purpose, FastAPI runs it in the thread pool, so a quarter loading the first time doesn't block the loop."""
    try:
        return get_quarter_store(quarter_id)
    except QuarterNotAvailableError as e:
        raise HTTPException(status_code=404, detail=str(e))
