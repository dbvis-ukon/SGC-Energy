# house_connections (dir)

Connects every house to the street network.

## Files

| File                                                         | Content                                                                                                                                   |
|--------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------|
| [`house_connection_helper.py`](./house_connection_helper.py) | For each plot, finds the main buildings (with their auxiliary ones), adds a node at their centroid, snaps it onto the nearest street and returns the lookup from building to street node. |
