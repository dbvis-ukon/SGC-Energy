import re
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import pandas as pd
from pandas import DataFrame
from shapely import LineString, Point

from app.config.base_paths import RAW_DATA_PATH
from app.processing.data_parsing.geo_projections_config import WGS84_CRS, LOCALIZED_CRS


# Custom parser for the Small World GIS
def read_dgs_to_dataframe(filename: Path) -> dict[str, pd.DataFrame]:
    tables = defaultdict(list)
    current_table = None
    headers = []

    filepath = RAW_DATA_PATH / filename

    # need to use Windows ANSI (Western EU) aka. cp1252 for special characters, since its stored as a text file
    with open(filepath, encoding="cp1252") as f:
        for line in f:
            line = line.strip()

            # Skip comment lines or blank lines
            if not line or line.startswith("*"):
                continue

            # New table
            if line.startswith("$$"):
                parts = line[2:].split(";")
                current_table = parts[0]
                headers = [re.sub(r"\(.*?\)", "", h).strip() for h in parts[1:]]
                continue

            # Skip garbage line before first $$ (e.g. "     1")
            if current_table is None:
                continue

            # Parse data row
            values = line.split(";")
            row = dict(zip(headers, values))
            tables[current_table].append(row)

    # Convert each table into a DataFrame
    dataframes = {name: pd.DataFrame(rows) for name, rows in tables.items()}
    return dataframes


def parse_gps_df_to_gdf(df: pd.DataFrame, debug=False) -> gpd.GeoDataFrame:
    if debug:
        print(df.head())

    # ensure we have coordinates per row
    df_filtered = df[(df['GPSlat'].notna()) & (df['GPSlon'].notna())]
    df_filtered = df_filtered[(df_filtered['GPSlat'] != '') & (df_filtered['GPSlon'] != '')]

    # Ensure coordinates are float
    df_filtered['GPSlon'] = df_filtered['GPSlon'].astype(float)
    df_filtered['GPSlat'] = df_filtered['GPSlat'].astype(float)

    # Create geometry column
    geometry = [Point(xy) for xy in zip(df_filtered['GPSlon'], df_filtered['GPSlat'])]

    # Build GeoDataFrame, reproject and drop old coords
    new_gdf = gpd.GeoDataFrame(df_filtered, geometry=geometry, crs=WGS84_CRS)
    new_gdf = new_gdf.to_crs(LOCALIZED_CRS)
    new_gdf = new_gdf.drop(columns=['GPSlat', 'GPSlon'])

    return new_gdf


def parse_connections(df: pd.DataFrame) -> gpd.GeoDataFrame:
    rows = []

    for row_index, row in df.iterrows():
        num_coords = int(row['GPScoords:SIZEROW'])  # variable length of the attached coords
        num_coord_parts = int(row['GPScoords:SIZECOL'])  # should always be 2 for lat and lon

        if num_coords < 2:
            continue  # skip since we need at least two coordinates for a line
        if num_coord_parts < 2:
            continue  # skip because we need both lat and lon, a third column or beyond is ignored

        curr_coord_list = []

        for coord_index in range(num_coords):
            # we need lon, lat pairs so iterate reversely here, remember range has first value incl. and second excl.
            curr_coord_list.append(
                [row[f'GPScoords:{coord_index}:{sub_index}'] for sub_index in range(num_coord_parts - 1, -1, -1)]
            )

        # Build the row dictionary and keep out the GPS columns
        new_row = {k: v for k, v in row.items() if not str(k).startswith('GPS')}
        # Validate coordinate list before building geometry
        try:
            if len(curr_coord_list) >= 2 and all(
                    None not in coord and not any(pd.isna(c) for c in coord) for coord in curr_coord_list):
                new_row['geometry'] = LineString(curr_coord_list)
                rows.append(new_row)
            else:
                # Optionally log or skip invalid rows
                print(f"Skipping row {row_index}: insufficient or invalid coordinates")
        except Exception as e:
            print(f"Error building LineString for row {row_index}: {e}")

    # Build GeoDataFrame
    new_gdf = gpd.GeoDataFrame(rows, geometry='geometry', crs=WGS84_CRS)
    new_gdf = new_gdf.to_crs(LOCALIZED_CRS)

    return new_gdf


def parse_line_types(df: DataFrame) -> DataFrame:
    rename_map = {
        'FID': 'local_type_id',  # together with the sub_net_id, this is unique
        'loc_name': 'name',
        'sline': 'ampacity',  # Strombelastbarkeit (in Erde) in kA
        'rline': 'resistance',  # Widerstand (R) in Ohm / km
        'xline': 'reactance',  # Blindwiderstand (Reaktanz) (X) in Ohm / km
        'uline': 'voltage',  # Spannung (U) in kiloVolt
        'rtemp': 'rated_temperature',  # Rated Temperature (degree C)
    }

    filtered_df = df[rename_map.keys()].rename(columns=rename_map)

    return filtered_df


def add_sub_id_column(df: pd.DataFrame | gpd.GeoDataFrame, curr_sub_id,
                      sub_id_col_name="sub_net_id") -> pd.DataFrame | gpd.GeoDataFrame:
    # add column with id
    df[sub_id_col_name] = curr_sub_id

    # reorder so the id is at the very front
    cols = [sub_id_col_name] + [col for col in df.columns if col != sub_id_col_name]

    return df[cols]


def read_all_grid_network_tables(paths: list[Path]):
    # Prepare empty dataframes to append into
    all_points = gpd.GeoDataFrame()
    all_lines = gpd.GeoDataFrame()
    all_cable_types = pd.DataFrame()

    for idx, curr_path in enumerate(paths):
        sub_lv_net_id = idx + 1  # Add this to track source

        # Read and parse raw tables
        new_tables = read_dgs_to_dataframe(curr_path)

        # Parse and tag with sub_lv_net_id
        points_gdf = parse_gps_df_to_gdf(new_tables["ElmTrfstat"])
        points_gdf = add_sub_id_column(points_gdf, sub_lv_net_id)

        lines_gdf = parse_connections(new_tables["ElmLne"])
        lines_gdf = add_sub_id_column(lines_gdf, sub_lv_net_id)

        cable_types_df = parse_line_types(new_tables["TypLne"])
        cable_types_df = add_sub_id_column(cable_types_df, sub_lv_net_id)

        # Append to master frames
        all_points = pd.concat([all_points, points_gdf], ignore_index=True)
        all_lines = pd.concat([all_lines, lines_gdf], ignore_index=True)
        all_cable_types = pd.concat([all_cable_types, cable_types_df], ignore_index=True)

    return all_points, all_lines, all_cable_types

# conn_points_gdf = parse_gps_df_to_gdf(new_tables[table_names[2]])  # ElmTrfstat: 255 Trafo and HA
# terms_gdf = parse_gps_df_to_gdf(new_tables[table_names[3]])  # ElmTerm: 679
# cable_type_ids = new_tables[table_names[4]]["FID"].unique()  # TypLne: 65 # KabelTypen
# lines_gdf = parse_connections(new_tables[table_names[5]])  # ElmLne: 508
# line_segments = new_tables[table_names[6]] # ElmLnesec: 710
