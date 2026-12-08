# graph_helper (dir)

Graph operations shared by the simplification steps.

## Files

| File                                     | Content                                                                                                                                                     |
|------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`graph_helper.py`](./graph_helper.py)   | Edge and node bookkeeping: resolving ids, reconnecting removed nodes, splitting edges, inserting crossing nodes, and dropping streets that run too close along building walls (limits per street type). |
| [`graph_cycles.py`](./graph_cycles.py)   | Finds the cycles in the graph, turns them into polygons and groups neighboring cycles into clusters.                                                        |
| [`graph_debug_draw.py`](./graph_debug_draw.py) | Plots of the network, graph and polygons for debugging.                                                                                               |
