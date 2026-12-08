import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Union, Any, Optional

from app.config.base_paths import CACHE_PATH
from app.local_logging import PRINT_WARN, PRINT_RESET, PRINT_BOLD
from app.processing.caching.json_codec import read_json_cache, write_json_cache, canonical_encode

_HASH_JSON_ENCODER = json.JSONEncoder(sort_keys=True, separators=(",", ":"), ensure_ascii=False)

InputParams = dict[str, Any] | list[Any]


def get_cache_path(cache_name: str):
    curr_cache_file_name = f'.{cache_name}.meta.cache'
    return Path(CACHE_PATH, curr_cache_file_name)


def hash_file_metadata(basepath: Path, filenames: list[Path]) -> tuple[
    str, dict[str, dict[str, Union[str, float, int]]]]:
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


def load_cache_meta(cache_file_path: Path) -> dict[str, Any] | None:
    try:
        with cache_file_path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def save_cache_hash(cache_name: str, hash_str: str, meta: dict[str, Any]):
    cache_content = {"hash": hash_str, **meta}  # everything except "hash" is for debugging / messages
    with get_cache_path(cache_name).open("w", encoding="utf-8") as f:
        json.dump(cache_content, f, indent=2, ensure_ascii=False)

    # Write JSON with UTF-8 encoding and ensure special characters are preserved
    with get_cache_path(cache_name).open("w", encoding="utf-8") as f:
        json.dump(cache_content, f, indent=2, ensure_ascii=False)


def hash_input_params(
        params: Optional[InputParams],
        *,
        float_precision: Optional[int] = None,
) -> tuple[str, Any]:
    obj = params if params is not None else {}
    if not isinstance(obj, (dict, list)):
        raise TypeError(f"input_params must be a dict or list, got {type(obj).__name__}")

    canonical = canonical_encode(obj, float_precision=float_precision)

    hash_md5 = hashlib.md5()
    for chunk in _HASH_JSON_ENCODER.iterencode(canonical):  # streams, no giant string in memory
        hash_md5.update(chunk.encode())
    return hash_md5.hexdigest(), canonical


def validate_cache(cache_name: str,
                   basepath: Optional[Path] = None,
                   raw_data_filenames: Optional[list[Path]] = None,
                   cache_data_filenames: Optional[list[str]] = None,
                   cache_path: Path = CACHE_PATH,
                   input_params: Optional[InputParams] = None,
                   store_input_params: bool = True,
                   ) -> tuple[bool, str, dict[str, Any]]:
    is_valid = False
    suffixes = (".json", ".json.gz")
    raw_data_filenames = raw_data_filenames or []
    cache_data_filenames = cache_data_filenames or []
    basepath = basepath or Path()

    cached_meta = load_cache_meta(get_cache_path(cache_name))
    raw_hash, raw_meta = hash_file_metadata(basepath, raw_data_filenames)
    params_hash, params_canonical = hash_input_params(input_params)

    combined_hash = hashlib.md5(f"{raw_hash}:{params_hash}".encode()).hexdigest()
    curr_meta = {
        "raw_file_hash": raw_hash,
        "input_params_hash": params_hash,
        "raw_file_metadata": raw_meta,
    }
    if store_input_params:
        curr_meta["input_params"] = params_canonical

    def has_cached_variant(name: str) -> bool:
        return any((cache_path / name).with_suffix(s).exists() for s in suffixes)

    check_cached_files = [has_cached_variant(name) for name in cache_data_filenames]

    if not all(check_cached_files):
        print(f"{PRINT_WARN}[Cache] Missing cached files: {PRINT_RESET}")
        for name, ok in zip(cache_data_filenames, check_cached_files):
            if not ok:
                tried = [str(Path(name).with_suffix(s)) for s in suffixes]
                print(f"{PRINT_WARN}[Cache] Could not find cached file for {PRINT_BOLD}{name}{PRINT_RESET}"
                      f"{PRINT_WARN}. Tried: {', '.join(tried)}{PRINT_RESET}")
        print(f"[Cache] Reprocessing {cache_name}...")
    elif cached_meta is not None and cached_meta.get("hash") == combined_hash:
        print(f"[Cache] No changes in raw files or input params. Loading cache {cache_name}...")
        is_valid = True
    else:
        if cached_meta is None:
            reason = "No (readable) cache meta file"
        elif cached_meta.get("input_params_hash") != params_hash:
            reason = "Input parameters changed"
        else:
            reason = "Detected changes in raw files"
        print(f"{PRINT_WARN}[Cache] {reason}. Reprocessing {cache_name}...{PRINT_RESET}")

    return is_valid, combined_hash, curr_meta


def read_cached_files(cache_names: list[str], cache_path: Path = CACHE_PATH) -> dict[str, Any]:
    """
    Try loading <name>.json[.gz]-> arbitrary dict/list (using tagged codec)
    """
    results: dict[str, Any] = {}

    for name in cache_names:
        base = cache_path / name

        json_path = base.with_suffix(".json")
        json_gz_path = base.with_suffix(".json.gz")

        if json_path.exists():
            results[name] = read_json_cache(json_path)
        elif json_gz_path.exists():
            results[name] = read_json_cache(json_gz_path)
        else:
            raise FileNotFoundError(f"No cached file found for '{name}'")

    return results


def write_cached_files(
        to_store: dict[str, Any],
        *,
        json_compress: bool = False,
        json_float_precision: Optional[int] = None,
        pretty_json: bool = False,
) -> None:
    """
    Writing dict/list as <name>.json[.gz] via tagged codec (round-trips tuples/sets/non-string keys)
    """
    for name, obj in to_store.items():
        if isinstance(obj, (dict, list, set, tuple)):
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
