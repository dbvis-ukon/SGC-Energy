# simplification (dir)

Simplifies the street graph. Streets are processed by type; where cycles form a dense cluster (junctions,
roundabouts, parallel lanes), the cluster's area is replaced by center lines computed from a Voronoi diagram of its
outline, connected to the streets that enter it.

## Files

| File                                                   | Content                                                                                                                                       |
|--------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| [`simplify_streets.py`](./simplify_streets.py)         | `simplify_street_network`: the main loop over street types and clusters; removed nodes are remembered so later streets snap to their replacements. Also `prune_dead_ends` and `dfs_renumber`. |
| [`cluster_simplification.py`](./cluster_simplification.py) | Classifies where streets enter a cluster, samples its outline and computes the inner Voronoi center lines; very thin shapes fall back to a single center point. |
| [`cluster_paths.py`](./cluster_paths.py)               | Connects the entry points through the center lines, simplifies the resulting paths and turns them into new nodes and edges.                    |
