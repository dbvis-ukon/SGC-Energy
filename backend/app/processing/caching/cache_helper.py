import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Union, Any, Optional

import geopandas as gpd
import pandas as pd

from app.config.base_paths import CACHE_PATH
from app.logging import PRINT_WARN, PRINT_RESET, PRINT_BOLD
from app.processing.caching.json_codec import read_json_cache, write_json_cache


def get_cache_path(cache_name: str):
    curr_cache_file_name = f'.{cache_name}.meta.cache'
    return Path(CACHE_PATH, curr_cache_file_name)


def hash_file_metadata(basepath: Path, filenames: list[Path]) -> tuple[str, dict[str, dict[str, Union[str, float, int]]]]:
    """
    Create a hash based on file paths, modified time, and size (no content).
    Return metadata for all files.
    """
    hash_md5 = hashlib.md5()
    file_metadata = {}

    for index, filename in enumerate(sorted(filenames)):
        file_path = basepath / filename
        if not file_path.exists():
            raise FileNotFoundError(f"Missing expected input: {file_path}")
        stat = file_path.stat()

        last_modified = stat.st_mtime

        metadata = {
            "raw_file_name": file_path.name,
            "raw_file_size": stat.st_size,
            "last_modified": last_modified,
            "last_modified_gmt": datetime.fromtimestamp(last_modified).isoformat(),
        }

        file_metadata[f"file {index}"] = metadata

        meta_str = f"{metadata['raw_file_name']}:{metadata['raw_file_size']}:{metadata['last_modified']}"
        hash_md5.update(meta_str.encode())

    return hash_md5.hexdigest(), file_metadata


def load_cache_hash(cache_file_path: Path) -> str | None:
    try:
        with cache_file_path.open("r", encoding="utf-8") as f:
            return json.load(f)["hash"]
    except FileNotFoundError:
        return None


def save_cache_hash(cache_name: str, hash_str: str, meta:  dict[str, dict[str, Union[str, float, int]]]):
    cache_content = {
        "hash": hash_str,
        "raw_file_metadata": meta # this is for debugging and readability, only the hash gets parsed in validation
    }

    # Write JSON with UTF-8 encoding and ensure special characters are preserved
    with get_cache_path(cache_name).open("w", encoding="utf-8") as f:
        json.dump(cache_content, f, indent=2, ensure_ascii=False)


def validate_cache(cache_name: str,
                   basepath: Path,
                   raw_data_filenames: list[Path],
                   cache_data_filenames: list[str],
                   cache_path: Path = CACHE_PATH) -> tuple[
    bool, str,  dict[str, dict[str, Union[str, float, int]]]]:
    cached_hash = load_cache_hash(get_cache_path(cache_name))
    curr_raw_file_hash, curr_raw_file_meta = hash_file_metadata(basepath, raw_data_filenames)

    is_valid = False

    # set once, reuse in both read/validate
    SUFFIXES = (".parquet", ".csv", ".json", ".json.gz")

    def has_cached_variant(name: str) -> bool:
        return any((cache_path / name).with_suffix(s).exists() for s in SUFFIXES)

    # names without extensions
    check_cached_files = [has_cached_variant(name) for name in cache_data_filenames]

    if not all(check_cached_files):
        print(f"{PRINT_WARN}[Cache] Missing cached files: {PRINT_RESET}")
        for name, ok in zip(cache_data_filenames, check_cached_files):
            if not ok:
                tried = [str(Path(name).with_suffix(s)) for s in SUFFIXES]
                print(f"{PRINT_WARN}[Cache] Could not find cached file for {PRINT_BOLD}{name}{PRINT_RESET}{PRINT_WARN}. Tried: {', '.join(tried)}{PRINT_RESET}")
        print(f"[Cache] Reprocessing {cache_name}...")
    else:
        is_valid_hash = cached_hash == curr_raw_file_hash
        if is_valid_hash:
            print(f"[Cache] No changes in raw files. Loading cache {cache_name}...")
            is_valid = True
        else:
            print(f"{PRINT_WARN}[Cache] Detected changes in raw files (or meta file). Reprocessing {cache_name}...{PRINT_RESET}")

    return is_valid, curr_raw_file_hash, curr_raw_file_meta


def read_cached_files(cache_names: list[str], cache_path: Path = CACHE_PATH) -> dict[str, Any]:
    """
    Load any mix of:
      - <name>.parquet  -> GeoDataFrame (if geometry present) via gpd.read_parquet
      - <name>.csv      -> DataFrame
      - <name>.json[.gz]-> arbitrary dict/list (using tagged codec)
    """
    results: dict[str, Any] = {}

    for name in cache_names:
        base = cache_path / name

        parquet_path = base.with_suffix(".parquet")
        csv_path     = base.with_suffix(".csv")
        json_path    = base.with_suffix(".json")
        json_gz_path = base.with_suffix(".json.gz")

        if parquet_path.exists():
            # geopandas gracefully returns GeoDataFrame if geometry is present
            results[name] = gpd.read_parquet(parquet_path)
        elif csv_path.exists():
            results[name] = pd.read_csv(csv_path)
        elif json_path.exists():
            results[name] = read_json_cache(json_path)
        elif json_gz_path.exists():
            results[name] = read_json_cache(json_gz_path)
        else:
            raise FileNotFoundError(f"No cached file found for '{name}'")

    return results


def write_cached_files(
        to_store: dict[str, Any],
        *,
        prefer_parquet: bool = True,
        json_compress: bool = False,
        json_float_precision: Optional[int] = None,
        pretty_json: bool = False,
) -> None:
    """
    Store values by type:
      - GeoDataFrame -> <name>.parquet
      - DataFrame    -> <name>.parquet (if prefer_parquet) else <name>.csv
      - dict/list    -> <name>.json[.gz] via tagged codec (round-trips tuples/sets/non-string keys)
    """
    for name, obj in to_store.items():
        if isinstance(obj, gpd.GeoDataFrame):
            obj.to_parquet(CACHE_PATH / f"{name}.parquet", index=False)
        elif isinstance(obj, pd.DataFrame):
            if prefer_parquet:
                obj.to_parquet(CACHE_PATH / f"{name}.parquet", index=False)
            else:
                obj.to_csv(CACHE_PATH / f"{name}.csv", index=False)
        elif isinstance(obj, (dict, list, set, tuple)):
            # Always use JSON for generic containers
            target = CACHE_PATH / f"{name}.json{".gz" if json_compress else ""}"
            write_json_cache(
                target,
                obj,
                float_precision=json_float_precision,
                compress=json_compress,
                indent=2 if pretty_json else None,
            )
        else:
            raise TypeError(f"Unsupported type for {name}: {type(obj)}")


def dev_invalidate_cache_from_raw_file(basepath: Path, filename: Path):
    raw_file_path = Path(basepath / filename)
    raw_file_path.touch()
    print(f"[Dev] Test: touched file {raw_file_path}")


def dev_invalidate_cache_from_meta_file(cache_name: str):
    meta_file_path = get_cache_path(cache_name)
    if meta_file_path.exists():
        meta_file_path.unlink()
        print(f"[Dev] Test: Deleted cache meta file: {meta_file_path}")
    else:
        print(f"[Dev] Test: No cache meta file to delete: {meta_file_path}")
