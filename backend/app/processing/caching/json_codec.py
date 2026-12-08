# -------------------------
# Tagged JSON encoder/decoder
# -------------------------
import base64
import gzip
import json
from pathlib import Path
from typing import Any, Optional

from shapely import wkb
from shapely.geometry.base import BaseGeometry


def _encode(obj: Any, *, float_precision: Optional[int] = None) -> Any:
    """Turn any supported Python structure into plain-JSON-serializable data."""
    # Fast path for primitives
    if obj is None or isinstance(obj, (str, bool, int)):
        return obj
    if isinstance(obj, float):
        return round(obj, float_precision) if float_precision is not None else obj
    if isinstance(obj, list):
        return [_encode(x, float_precision=float_precision) for x in obj]
    if isinstance(obj, tuple):
        return {"__type__": "tuple", "items": [_encode(x, float_precision=float_precision) for x in obj]}
    if isinstance(obj, set):
        return {"__type__": "set", "items": [_encode(x, float_precision=float_precision) for x in obj]}
    if isinstance(obj, dict):
        # Keys can be anything (including tuples), so store as pairs
        return {
            "__type__": "dict",
            "items": [
                [_encode(k, float_precision=float_precision), _encode(v, float_precision=float_precision)]
                for k, v in obj.items()
            ],
        }
    if isinstance(obj, BaseGeometry):
        return {
            "__type__": "shapely",
            "wkb": base64.b64encode(obj.wkb).decode("ascii"),
        }
    # Fallback for TypedDict, NewType, etc. (they look like dict/int at runtime)
    if hasattr(obj, "__iter__") and not isinstance(obj, (bytes, bytearray)):
        # last-resort: try to coerce iterables to list
        try:
            return [_encode(x, float_precision=float_precision) for x in obj]
        except Exception:
            pass
    raise TypeError(f"Unsupported type for JSON cache: {type(obj)}")


def _decode(obj: Any) -> Any:
    """Rebuild Python structures from tagged JSON."""
    if isinstance(obj, list):
        return [_decode(x) for x in obj]
    if isinstance(obj, dict):
        t = obj.get("__type__")
        if t == "tuple":
            return tuple(_decode(x) for x in obj["items"])
        if t == "set":
            return set(_decode(x) for x in obj["items"])
        if t == "dict":
            return {_decode(k): _decode(v) for k, v in obj["items"]}
        if t == "shapely":
            return wkb.loads(base64.b64decode(obj["wkb"]))
        # Plain dict with string keys
        return {k: _decode(v) for k, v in obj.items()}
    return obj


def write_json_cache(
        path: Path,
        data: Any,
        *,
        float_precision: Optional[int] = None,
        compress: bool = False,
        indent: Optional[int] = None,  # set to 2 for human-readable
) -> None:
    encoded = _encode(data, float_precision=float_precision)
    text = json.dumps(encoded, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":"))
    tmp = path.with_suffix(path.suffix + ".tmp")
    if compress or path.suffix.endswith(".gz"):
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            f.write(text)
    else:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
    tmp.replace(path)


def read_json_cache(path: Path) -> Any:
    if path.suffix.endswith(".gz"):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            raw = json.load(f)
    else:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    return _decode(raw)


def _canonical_dumps(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _canonicalize_encoded(enc: Any) -> Any:
    """Make encoded data order-independent where order has no meaning (dict items, set items)."""
    if isinstance(enc, list):
        return [_canonicalize_encoded(x) for x in enc]
    if isinstance(enc, dict):
        t = enc.get("__type__")
        if t == "dict":
            items = [[_canonicalize_encoded(k), _canonicalize_encoded(v)] for k, v in enc["items"]]
            items.sort(key=lambda kv: _canonical_dumps(kv[0]))
            return {"__type__": "dict", "items": items}
        if t == "set":
            items = [_canonicalize_encoded(x) for x in enc["items"]]
            items.sort(key=_canonical_dumps)
            return {"__type__": "set", "items": items}
        if t == "tuple":
            return {"__type__": "tuple", "items": [_canonicalize_encoded(x) for x in enc["items"]]}
        return {k: _canonicalize_encoded(v) for k, v in enc.items()}  # e.g. shapely: already deterministic
    return enc


def canonical_encode(obj: Any, *, float_precision: Optional[int] = None) -> Any:
    """Encode with the cache codec, then normalize so equal inputs always give identical JSON."""
    return _canonicalize_encoded(_encode(obj, float_precision=float_precision))


def canonical_dumps(obj: Any, *, float_precision: Optional[int] = None) -> str:
    return _canonical_dumps(canonical_encode(obj, float_precision=float_precision))
