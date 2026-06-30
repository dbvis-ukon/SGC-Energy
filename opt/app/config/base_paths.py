import os
from pathlib import Path
from functools import lru_cache
from typing import Optional

# Public constants (to be assigned once)
PATH_ROOT_DIR: Path


from pathlib import Path

def project_root():
    path = Path(__file__).resolve()
    for parent in path.parents:
        if (parent / "pyproject.toml").exists():
            return parent
    raise RuntimeError("Project root not found")


# Default inits with explicit error handling to fail early
PATH_ROOT_DIR = project_root()

# Derived constants for direct import
RAW_DATA_PATH = PATH_ROOT_DIR / "raw_data"
RETROFIT_PRINT_PATH = PATH_ROOT_DIR / "pics"
CACHE_PATH = PATH_ROOT_DIR / "cache"
DOCS_INT_PATH = PATH_ROOT_DIR / "docs_int"


