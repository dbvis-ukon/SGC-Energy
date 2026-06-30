from pathlib import Path

import geopandas as gpd
from matplotlib import pyplot as plt
from shapely import Point, LineString

from app.config.base_paths import CACHE_PATH
from app.processing.caching.cache_helper import validate_cache, read_cached_files, write_cached_files, save_cache_hash, \
    dev_invalidate_cache_from_meta_file
from app.processing.data_graph_simplification.street_house_connection_helper import connect_houses
from app.processing.data_graph_simplification.street_network_helper import street_color_map, manual_filter, \
    dfs_renumber, simplify_street_network
from app.processing.data_matching.plots.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing import LOCALIZED_CRS
from app.processing.data_parsing.osm.osm_graph_types import OSMNode, OSMEdge
from app.processing.data_parsing.osm.osm_parser import FILEPATH_LOCALIZED_OSM_EDGES, FILEPATH_LOCALIZED_OSM_NODES
from app.processing.data_parsing.plots.plot_parser import FILE_NAME_LOCALIZED_PLOTS

# Debug
DEBUG_FLAG: bool = False

CACHE_NAME = "street_network_data"
FILE_NAME_SIMPLE_STREETS = 'simple_streets'


def create_simplified_street_network_data(
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
        osm_nodes: list[OSMNode],
        osm_edges: list[OSMEdge]
):
    filtered_plots, filtered_nodes, filtered_streets, polygons, nodes_by_id = simplify_street_network(plots_data,
                                                                                                      building_data,
                                                                                                      osm_nodes,
                                                                                                      osm_edges)

    filtered_nodes, filtered_streets = manual_filter(osm_nodes, osm_edges)

    filtered_nodes, filtered_streets, nodes_by_id = dfs_renumber(filtered_nodes, filtered_streets)

    connect_houses(plots_data, building_data, filtered_nodes, filtered_streets, nodes_by_id)

    filtered_nodes, filtered_streets, nodes_by_id = dfs_renumber(filtered_nodes, filtered_streets)

    # Debug view
    if DEBUG_FLAG:

        gdf_debug_plots = gpd.GeoDataFrame(
            plots_data,
            geometry=[d["model"] for d in plots_data],
            crs=LOCALIZED_CRS
        )

        gdf_debug_buildings = gpd.GeoDataFrame(
            building_data,
            geometry=[d["model"]["geometry"] for d in building_data],
            crs=LOCALIZED_CRS
        )

        gdf_debug_filter_plots = gpd.GeoDataFrame(
            geometry=filtered_plots,
            crs=LOCALIZED_CRS
        )

        gdf_debug_cycles = gpd.GeoDataFrame(
            polygons,
            geometry=polygons,
            crs=LOCALIZED_CRS
        )

        # house_points_gdf = gpd.GeoDataFrame(
        #     new_nodes,
        #     geometry=[Point(xy) for xy in [node["coord"] for node in new_nodes]],
        #     crs=LOCALIZED_CRS,
        # )
        #
        # side_house_points_gdf = gpd.GeoDataFrame(
        #     new_side_nodes,
        #     geometry=[Point(xy) for xy in [node["coord"] for node in new_side_nodes]],
        #     crs=LOCALIZED_CRS,
        # )

        # prepare nodes and edges as gdf
        nodes_gdf = gpd.GeoDataFrame(
            filtered_nodes,
            geometry=[Point(xy) for xy in [node["coord"] for node in filtered_nodes]],
            crs=LOCALIZED_CRS,
        )

        # prepare street edges as gdf:
        edge_data = []

        for row in filtered_streets:
            coords = [nodes_by_id[a]["coord"] for a in row["node_ids"]]

            edge_data.append({
                "geometry": LineString(coords),
                "type": row["type"],
                "edge_id": row["edge_id"]  # optional but useful
            })

        streets_gdf = gpd.GeoDataFrame(
            edge_data,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        fig, ax = plt.subplots(figsize=(20, 20))

        gdf_debug_plots.plot(
            ax=ax,
            color="green",
            edgecolor="blue",
            alpha=0.3
        )

        # for _, row in gdf_debug_plots.iterrows():
        #     c = row.geometry.centroid
        #     ax.annotate(
        #         str(row["id"]),
        #         xy=(c.x, c.y),
        #         fontsize=6,
        #         ha="center",
        #         va="center",
        #         color="black"
        #     )

        # gdf_debug_filter_plots.plot(
        #     ax=ax,
        #     color="green",
        #     edgecolor="lightgreen",
        #     alpha=0.3
        # )
        #
        gdf_debug_buildings.plot(
            ax=ax,
            color="blue",
            edgecolor="lightblue",
            alpha=0.3
        )
        #
        # gdf_debug_cycles.plot(
        #     ax=ax,
        #     color="red",
        #     edgecolor="pink",
        #     alpha=0.3
        # )

        for street_type, subset in streets_gdf.groupby("type"):
            subset.plot(
                ax=ax,
                color=street_color_map.get(street_type, "grey"),
                linewidth=1.5,
                label=street_type
            )

        # Display edge IDs at the midpoint of each edge
        for _, row in streets_gdf.iterrows():
            midpoint = row.geometry.interpolate(0.5, normalized=True)
            ax.annotate(
                str(row["edge_id"]),
                xy=(midpoint.x, midpoint.y),
                fontsize=6,
                ha="center",
                va="center",
                color="black"
            )

        ax.legend()

        nodes_gdf.plot(
            ax=ax,
            color='red',
            alpha=0.5,
            markersize=30
        )

        # house_points_gdf.plot(
        #     ax=ax,
        #     color='blue',
        #     alpha=0.5,
        #     markersize=30
        # )
        #
        # side_house_points_gdf.plot(
        #     ax=ax,
        #     color='violet',
        #     alpha=0.5,
        #     markersize=20
        # )

        plt.show()

    return [0]


def load_simplified_street_network_data(
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
        osm_nodes: list[OSMNode],
        osm_edges: list[OSMEdge]
):
    # As this is not from a raw datasource, we set the input to the cached files from the plots, BUT we don't read them.
    # We use them to verify our cache, the data simply comes from the data store at this point in time.
    raw_file_names: list[Path] = []
    raw_file_idents = [FILE_NAME_LOCALIZED_PLOTS, FILEPATH_LOCALIZED_OSM_NODES, FILEPATH_LOCALIZED_OSM_EDGES]
    raw_data_path = CACHE_PATH

    # extensions in order of preference
    file_extensions = [".json", ".json.gz", ".csv", ".parquet"]

    for name in raw_file_idents:
        for ext in file_extensions:
            candidate = CACHE_PATH / f"{name}{ext}"
            if candidate.exists():
                raw_file_names.append(candidate)
                break
        else:
            raise FileNotFoundError(f"No cached file found for '{name}'")

    cache_file_names: list[str] = [FILE_NAME_SIMPLE_STREETS]

    # verify cache integrity and only load it when it's valid!
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, raw_data_path, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        matched_plots = cached_data[FILE_NAME_SIMPLE_STREETS]
    else:
        matched_plots = create_simplified_street_network_data(plots_data, building_data, osm_nodes, osm_edges)

        # Store to cache
        write_cached_files({
            FILE_NAME_SIMPLE_STREETS: matched_plots,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return matched_plots


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store, DataStore

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    data_store: DataStore = get_data_store()
    data_store.load_all()

    curr_plots_data: list[CleanPlotData] = get_data_store().clean_plot_data
    curr_building_data: list[CleanBuildingData] = get_data_store().clean_building_data
    curr_osm_nodes: list[OSMNode] = get_data_store().osm_nodes
    curr_osm_edges: list[OSMEdge] = get_data_store().osm_edges

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_simplified_street_network_data(curr_plots_data, curr_building_data, curr_osm_nodes, curr_osm_edges)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
