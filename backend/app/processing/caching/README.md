# caching (dir)

Lets each processing step skip its work when nothing changed. A step's cache is valid when the hash of its raw files'
metadata (and optional input parameters) matches the stored hash.

## Files

| File                                 | Content                                                                                                                                                                                                       |
|--------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`cache_helper.py`](./cache_helper.py) | `validate_cache`, `read_cached_files`, `write_cached_files` and `save_cache_hash`. The hash is saved only after the results are written, so an interrupted run never leaves a cache marked valid. `dev_invalidate_*` helpers force a step to rerun. |
| [`json_codec.py`](./json_codec.py)   | Tagged JSON: stores tuples, sets, dicts with non-string keys and shapely geometries so they come back as the same Python types. Also a canonical form for hashing.                                           |
