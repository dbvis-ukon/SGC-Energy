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
CACHE_PATH = PATH_ROOT_DIR / "cache"

DEBUG_OUTPUT_PATH = PATH_ROOT_DIR / "debug_output"
DEBUG_RETROFIT_PATH = DEBUG_OUTPUT_PATH / "retrofit"
DEBUG_GRID_PATH = DEBUG_OUTPUT_PATH / "grid"
DEBUG_SOLUTIONS_PATH = DEBUG_OUTPUT_PATH / "solutions"
DEBUG_MODEL_EXPORT_PATH = DEBUG_OUTPUT_PATH / "model_export"


