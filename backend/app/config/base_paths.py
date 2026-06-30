import os
from pathlib import Path
from functools import lru_cache
from typing import Optional

# Public constants (to be assigned once)
PATH_ROOT_DIR: Path
PATH_DATA_DIR: Path


@lru_cache(maxsize=1)
def project_root() -> Path:
    p = Path(os.getenv("PROJECT_ROOT", Path.cwd())).resolve()
    if not p.is_dir():
        raise FileNotFoundError(f"Project root not found: {p}")
    return p


@lru_cache(maxsize=1)
def data_dir() -> Path:
    root = project_root()

    # TODO: add back possibility to provide path to the data via environment variable

    p = (root / "mount-data").resolve()
    if not p.is_dir():
        raise FileNotFoundError(f"Sample data dir not found: {p}")
    return p


# Default inits with explicit error handling to fail early
PATH_ROOT_DIR = project_root()
PATH_DATA_DIR = data_dir()

# Derived constants for direct import
RAW_DATA_PATH = PATH_DATA_DIR / "raw_data"
CACHE_PATH = PATH_ROOT_DIR / "cache"