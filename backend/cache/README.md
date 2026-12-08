# cache (dir)

Directory containing all the cached data, used only for local dev.

All valid data is stored in the DB and will be queried from there.

## Files

Each parser and processing step writes its results as JSON (e.g. `clean_buildings.json`, `simple_street_edges.json`) plus a
meta file with a hash of the raw files and input parameters it was built from. On the next run the step reads the
cache instead of recomputing, as long as the hash still matches. Delete a file (or the whole folder) to force a step to
run again.
