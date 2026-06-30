import os
import zipfile
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import pandas as pd
from geopandas import GeoDataFrame
from shapely import Polygon, MultiPolygon
from shapely.geometry.base import BaseGeometry

from app.config.base_paths import RAW_DATA_PATH
from app.processing.data_parsing.geo_projections_config import LOCALIZED_CRS
from app.processing.data_parsing.plots.plot_types import DistrictAreaUse, PlotData, BuildingData


# Handle nan stemming from dataframes
def to_optional_str(val) -> str | None:
    return str(val) if not pd.isna(val) else None


# Data checks
def verify_plot_data(filename: Path, necessary_shape_files):
    shapefile_groups = defaultdict(set)

    filepath = RAW_DATA_PATH / filename

    with zipfile.ZipFile(filepath, 'r') as z:
        for name in z.namelist():
            base, ext = os.path.splitext(name)
            shapefile_groups[base].add(ext.lower())

    # Filter groups that look like valid shapefiles (have the file types matching)
    valid_shapefiles = [base for base, exts in shapefile_groups.items()
                        if {'.shp', '.shx', '.dbf'}.issubset(exts)]

    missing = [f for f in necessary_shape_files.values() if f not in valid_shapefiles]
    if missing:
        raise ValueError(f"Zip file {filename} is missing required shapefiles: {', '.join(missing)}")
    else:
        print("All required shapefiles are present.")


def handle_duplicate_plots(plots: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    filtered_plots = gpd.GeoDataFrame(
        plots.groupby("flstkennz").agg({
            "flurstnr": 'first',  # careful, these are keywords of the agg() function!
            "nutzart": lambda x: '; '.join(set(x)),
            "bez": lambda x: next((v for v in x if pd.notnull(v)), None),
            # take the first best value that's not None, else keep None
            "name": lambda x: next((v for v in x if pd.notnull(v)), None),
            # same as above
            "plot_area": 'first',
            "geometry": 'first'
        }).reset_index(), geometry='geometry'
    )

    filtered_plots.set_crs(LOCALIZED_CRS, inplace=True)

    return filtered_plots


def explode_geometry(
        geom: BaseGeometry,
) -> list[Polygon]:
    """
    Normalize geometry into a list of simple Polygons.
    """
    if geom is None or geom.is_empty:
        return []

    if isinstance(geom, Polygon):
        return [geom]

    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)

    raise TypeError(f"Unsupported geometry type: {type(geom)}")


def filter_plot_data(
        area_use: GeoDataFrame,
        plots: GeoDataFrame,
        plot_use: GeoDataFrame,
        buildings: GeoDataFrame,
        wanted_building_types: list[str]
) -> tuple[
    dict[int, DistrictAreaUse],
    dict[int, PlotData],
    dict[int, BuildingData],
]:
    district_area_use: dict[int, DistrictAreaUse] = {}

    for idx, (_, row) in enumerate(area_use.iterrows()):
        new_area_use = DistrictAreaUse(
            id=idx,
            geometry=row['geometry'],
            old_identifier=row['oid'],
            name=to_optional_str(row['name']),
            last_update=to_optional_str(row['aktualit']),
            area_use=row["nutzart"],
            description=to_optional_str(row['bez']),
        )

        district_area_use[idx] = new_area_use

    plots_data: dict[int, PlotData] = {}

    # combine plots with plot_use via plot id matching
    joined_plots = plots.merge(plot_use, left_on='flstkennz', right_on='flstkennz', how='inner')
    # because of the merge, we now have "geometry_x" and "geometry_y"
    filter_joined_plots: GeoDataFrame = joined_plots.rename(
        columns={"flaeche_x": 'plot_area', "geometry_x": 'geometry'})
    filter_joined_plots.set_geometry('geometry', inplace=True)  # tell Geopandas about the correct geometry
    # print(len(filter_joined_plots)) # 882
    filter_joined_plots = handle_duplicate_plots(filter_joined_plots)
    # print(len(filter_joined_plots)) # 861

    for idx, (_, row) in enumerate(filter_joined_plots.iterrows()):
        new_plot = PlotData(
            id=idx,
            geometry=row['geometry'],
            old_identifier=row['flstkennz'],
            plot_identifier=row['flurstnr'],
            name=to_optional_str(row['name']),
            area_use=row['nutzart'],
            description=to_optional_str(row['bez']),
            plot_area=row['plot_area']
        )

        plots_data[idx] = new_plot

    # Load building data
    building_data: dict[int, BuildingData] = {}

    next_id = 0  # guarantees uniqueness across splits

    for _, row in buildings.iterrows():
        polygons = explode_geometry(row["geometry"])  # could be multi-polygon, but we only want simple ones!

        for poly_idx, poly in enumerate(polygons):
            new_building = BuildingData(
                id=next_id,
                geometry=poly,
                old_identifier=row["oid"],
                name=to_optional_str(row['name']),
                building_use=to_optional_str(row["funktion"]),
                description=row["gebnutzbez"],
                raw_address=to_optional_str(row["lagebeztxt"]),
                ground_area=round(poly.area, 1),
                is_housing=row["funktion"] in wanted_building_types,
            )

            building_data[next_id] = new_building
            next_id += 1

    return district_area_use, plots_data, building_data
