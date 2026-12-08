import re

import geopandas as gpd
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
from shapely import Point, LineString, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.validation import explain_validity

from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge
from app.processing.data_matching.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.geo_helper import LOCALIZED_CRS

street_color_map = {
    'primary': "#ff7f0e",  # orange
    'secondary': "#2ca02c",  # green
    'tertiary': "#d62728",  # red
    'living_street': "#1f77b4",  # blue
    'residential': "#9467bd",  # purple
    'service': "#8c564b",  # brown
    'cycleway': "#e377c2",  # pink
    'track': "#bcbd22",  # olive
    'path': "#17becf",  # cyan
    'footway': "#7f7f7f",  # grey
    'pedestrian': "#e6ab02",  # gold
    'unclassified': "#393b79",  # navy
    'house_conn': "#000000",  # black
}


def draw_current_network(
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
        node_data: list[StreetNode],
        edge_data: list[StreetEdge],
        nodes_by_id: dict[int, StreetNode],
        cluster_polygons: list | None = None,
):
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

    # gdf_debug_cycles = gpd.GeoDataFrame(
    #     polygons,
    #     geometry=polygons,
    #     crs=LOCALIZED_CRS
    # )

    nodes_gdf = gpd.GeoDataFrame(
        node_data,
        geometry=[Point(xy) for xy in [node["coord"] for node in node_data]],
        crs=LOCALIZED_CRS,
    )

    # prepare street edges as gdf:
    new_edge_data = []

    for edge in edge_data:
        coords = [nodes_by_id[a]["coord"] for a in edge["node_ids"]]

        new_edge_data.append({
            "geometry": LineString(coords),
            "type": edge["type"],
            "edge_id": edge["edge_id"]  # optional but useful
        })

    if len(new_edge_data) == 0:
        streets_gdf = None
    else:
        streets_gdf = gpd.GeoDataFrame(
            new_edge_data,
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

    if not streets_gdf is None:

        for street_type, subset in streets_gdf.groupby("type"):
            subset.plot(
                ax=ax,
                color=street_color_map.get(street_type, "grey"),
                linewidth=1.5,
                label=street_type
            )

        # Display edge IDs at the midpoint of each edge
        for _, edge in streets_gdf.iterrows():
            midpoint = edge.geometry.interpolate(0.5, normalized=True)
            ax.annotate(
                str(edge["edge_id"]),
                xy=(midpoint.x, midpoint.y),
                fontsize=20 if edge["edge_id"] == -1 else 10,
                ha="center",
                va="center",
                color="red" if edge["edge_id"] == -1 else "grey"
            )

        ax.legend()

    nodes_gdf.plot(
        ax=ax,
        color='red',
        alpha=0.5,
        markersize=30
    )

    if len(nodes_gdf) != 0:
        for _, node in nodes_gdf.iterrows():
            ax.annotate(
                str(node["node_id"]),
                xy=node["coord"],
                fontsize=10,
                ha="center",
                va="center",
                color="black"
            )

    if cluster_polygons:
        cmap = plt.get_cmap("tab20")
        for i, poly in enumerate(cluster_polygons):
            gpd.GeoSeries([poly], crs=LOCALIZED_CRS).plot(
                ax=ax, color=cmap(i % 20), edgecolor="black", alpha=0.4
            )
            p = poly.representative_point()
            ax.annotate(f"C{i}", xy=(p.x, p.y), fontsize=14, ha="center", va="center", color="black")

    plt.show()


def draw_graph(
        node_coords: np.ndarray,
        edges,  # iterable of index pairs, -1 entries are skipped
        polygon: BaseGeometry | None = None,
        title: str = "",
        node_size: float = 4,
        annotate: bool = False,
):
    fig, ax = plt.subplots(figsize=(12, 12))

    if polygon is not None:
        gpd.GeoSeries([polygon], crs=LOCALIZED_CRS).plot(ax=ax, color="none", edgecolor="lightgrey")

    lines = [node_coords[[a, b]] for a, b in edges if a >= 0 and b >= 0]
    if lines:
        ax.add_collection(LineCollection(lines, colors="black", linewidths=0.8))

    if len(node_coords) > 0:
        ax.scatter(node_coords[:, 0], node_coords[:, 1], s=node_size, color="black", zorder=3)

    if annotate:
        for i, (x, y) in enumerate(node_coords):
            ax.annotate(str(i), xy=(x, y), xytext=(3, 3), textcoords="offset points", fontsize=7)

    if polygon is not None:
        # raw voronoi vertices can be far away, so frame on the polygon
        minx, miny, maxx, maxy = polygon.bounds
        pad = 0.1 * max(maxx - minx, maxy - miny)
        ax.set_xlim(minx - pad, maxx + pad)
        ax.set_ylim(miny - pad, maxy + pad)
    else:
        ax.autoscale_view()

    ax.set_title(title)
    ax.set_aspect("equal")
    plt.show()


def draw_polygons(
        polygons: list[Polygon],
        labels: list[str] | None = None,
        annotate_vertices: bool = True,
        title: str = "",
):
    fig, ax = plt.subplots(figsize=(12, 12))
    cmap = plt.get_cmap("tab10")

    for i, poly in enumerate(polygons):
        color = cmap(i % 10)
        label = labels[i] if labels else f"polygon {i}"
        coords = np.asarray(poly.exterior.coords)

        ax.plot(coords[:, 0], coords[:, 1], color=color, linewidth=1.5, label=label, zorder=2)
        ax.scatter(coords[:-1, 0], coords[:-1, 1], color=color, s=15, zorder=3)

        if annotate_vertices:
            for k, (x, y) in enumerate(coords[:-1]):
                ax.annotate(str(k), xy=(x, y), xytext=(3 + 6 * i, 3 + 6 * i),
                            textcoords="offset points", fontsize=7, color=color)

        if not poly.is_valid:
            reason = explain_validity(poly)
            match = re.search(r"\[([-\d.e+]+) ([-\d.e+]+)\]", reason)
            if match:
                x, y = float(match.group(1)), float(match.group(2))
                ax.scatter([x], [y], marker="x", s=150, color="red", zorder=4)
            print(f"{label}: {reason}")

    ax.legend()
    ax.set_title(title)
    ax.set_aspect("equal")
    plt.show()
