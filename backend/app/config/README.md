# config (dir)

Paths the pipeline reads from and writes to.

## Files

| File                             | Content                                                                                                                                                                                                  |
|----------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`base_paths.py`](./base_paths.py) | `RAW_DATA_PATH` (`mount-data/raw_data`) and `CACHE_PATH` (`cache`), relative to the project root: `PROJECT_ROOT` if set, otherwise the working directory. Fails at import if the data folder is missing. |
