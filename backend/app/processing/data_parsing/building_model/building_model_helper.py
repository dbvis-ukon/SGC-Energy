from pathlib import Path
from typing import Iterator
from zipfile import ZipFile

from lxml import etree
from lxml.etree import _Element
from pyproj import Transformer

from app.data_models.base_data_types import Coord3D
from app.processing.data_parsing.building_model.building_model_types import \
    RawBuilding3DModelData, SurfaceBuilding3DModelData
from app.processing.data_parsing.building_model.geometry_helper.model_geometry_helper import compute_origin
from app.processing.data_parsing.building_model.geometry_helper.planar_surfaces import process_building_model_surfaces
from app.processing.geo_helper.geometry_helper import reproject_geometry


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


def assert_offset_preserving(transformer: Transformer, at: Coord3D, tol_m: float = 0.1) -> None:
    """
    Local surface coords are metre offsets from the anchor. They stay valid in the
    target CRS only if 1 km east/north near the anchor is still ~1 km east/north there.
    """
    x, y = at[0], at[1]
    x0, y0 = transformer.transform(x, y)
    xe, ye = transformer.transform(x + 1000.0, y)
    xn, yn = transformer.transform(x, y + 1000.0)
    east, north = (xe - x0, ye - y0), (xn - x0, yn - y0)
    if (abs(east[0] - 1000) > tol_m or abs(east[1]) > tol_m
            or abs(north[0]) > tol_m or abs(north[1] - 1000) > tol_m):
        raise ValueError(
            f"Transformer {transformer.name} does not preserve local metric offsets "
            f"(east={east}, north={north}); transform only the anchor for display instead."
        )


def convert_raw_building_data(
        raw_buildings: list[RawBuilding3DModelData],
        transformer: Transformer,
) -> list[SurfaceBuilding3DModelData]:
    if not raw_buildings:
        return []

    # all processing happens in the source CRS of the LoD2 data
    global_origin = compute_origin(r["raw_building_model"]["local_origin"] for r in raw_buildings)

    buildings: list[SurfaceBuilding3DModelData] = []
    for record in raw_buildings:
        base = {k: v for k, v in record.items() if k != "raw_building_model"}
        buildings.append(SurfaceBuilding3DModelData(
            **base,
            building_geometry=process_building_model_surfaces(
                record["raw_building_model"], record["id"], global_origin,
            ),
        ))

        # last step: move world-space parts into the output CRS

        assert_offset_preserving(transformer, global_origin)
        ax, ay = transformer.transform(global_origin[0], global_origin[1])
        anchor: Coord3D = (ax, ay, global_origin[2])

        for b in buildings:
            geom = b["building_geometry"]
            geom["anchor"] = anchor
            geom["geometry"] = reproject_geometry(geom["geometry"], transformer)

    return buildings
