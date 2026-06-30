from pathlib import Path
from typing import Iterator
from zipfile import ZipFile

from geopandas import GeoDataFrame
from lxml import etree
from lxml.etree import _Element
from pyproj import Transformer

from app.processing.data_parsing.building_model.building_model_types import Raw3DGeometryType, \
    RawBuilding3DModelData, SurfaceBuilding3DModelData
from app.processing.data_parsing.building_model.gml_helper import CURR_NAMESPACES, extract_address
from app.processing.data_parsing.building_model.gml_surface_helper import parse_building_models
from app.processing.data_parsing.building_model.model_geometry_helper import compute_origin
from app.processing.data_parsing.building_model.planar_surface_helper import process_building_model_surfaces


def iter_citygml_files_from_zips(zip_paths: list[Path]) -> Iterator[tuple[Path, str, _Element]]:
    """
    Yields (zip_path, gml_name, xml_root)
    """
    for zip_path in zip_paths:
        if not zip_path.exists():
            raise FileNotFoundError(zip_path)

        with ZipFile(zip_path, "r") as zf:
            for name in zf.namelist():
                if not name.lower().endswith(".gml"):
                    continue

                with zf.open(name) as f:
                    # lxml needs a file-like object
                    tree = etree.parse(f)
                    root = tree.getroot()

                yield zip_path, name, root


def parse_citygml_root(
        root: _Element,
        raw_buildings: list[RawBuilding3DModelData],
        boundary: GeoDataFrame,
        transformer: Transformer
):
    # find the building tag encapsulating the remaining information
    buildings: _Element | None = root.findall(".//bldg:Building", namespaces=CURR_NAMESPACES)
    # print("building_candidate_num: " + str(len(buildings)))

    # TODO: maybe add tqdm to track progress as this can take some while
    for building_el in buildings:
        new_id = len(raw_buildings)

        # extract directly accessible attributes from the building element
        old_id = building_el.get("{http://www.opengis.net/gml}id") or "unknown"  # is an attribute and not child element
        creation_date = (
            el.text.strip()  # used for resolving the actual value if it exists
            if (el := building_el.find("core:creationDate", namespaces=CURR_NAMESPACES)) is not None
            else None
        )
        # height = (
        #     el.text.strip()  # see above
        #     if (el := building_el.find("bldg:measuredHeight", namespaces=CURR_NAMESPACES)) is not None
        #     else -1
        # )

        # parse addresses into known format for later matching
        curr_full_address = extract_address(building_el)

        # handle extracting the actual 3D data inside each building
        raw_building_models: list[Raw3DGeometryType] = parse_building_models(building_el, boundary, transformer)
        if len(raw_building_models) == 0:
            continue  # skip because it's probably outside boundary

        raw_record: RawBuilding3DModelData = {
            "id": new_id,
            "old_identifier": old_id,
            "created_at": creation_date,
            "raw_address": curr_full_address,
            "raw_building_geometry": raw_building_models
        }

        raw_buildings.append(raw_record)


def convert_raw_building_data(
        raw_buildings: list[RawBuilding3DModelData],
        transformer: Transformer,
) -> list[SurfaceBuilding3DModelData]:
    parsed_buildings: list[SurfaceBuilding3DModelData] = []

    # calculate global origin as fixed point for all future 3D coordinates
    global_origin = compute_origin(
        g["local_origin"] for record in raw_buildings for g in record["raw_building_geometry"])
    for group in raw_buildings:
        # process 3D data into better shape for further processing
        processed_building_models = process_building_model_surfaces(
            group["raw_building_geometry"],
            group["id"],
            global_origin,
            transformer
        )

        new_record = SurfaceBuilding3DModelData(
            **group,
            building_geometry=processed_building_models
        )
        parsed_buildings.append(new_record)

    return parsed_buildings
