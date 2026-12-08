from typing import Any

from pyproj import Transformer
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform

from app.data_models.base_data_types import Coord2D, Coord3D
from app.data_models.transport_types import Building3DMeshData, Base3DGeometryTransportType, GeoJSONGeometry, \
    CleanPlotDataTransportType, CleanBuildingDataTransportType
from app.processing.data_graph_simplification.simple_street_types import StreetNode
from app.processing.data_matching.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.building_model.building_model_types import SurfaceBuilding3DModelData
from app.processing.data_parsing.grid.grid_types.graph_types import GridNode
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData, DistrictAreaUse


def make_transformer(from_crs: str, to_crs: str) -> Transformer:
    return Transformer.from_crs(
        from_crs,
        to_crs,
        always_xy=True,  # IMPORTANT: ensures (x, y) = (lon, lat)
    )


def reproject_coord(
        coord: Coord2D,
        transformer: Transformer,
) -> Coord2D:
    x, y = coord
    lon, lat = transformer.transform(x, y)
    return float(lon), float(lat)


def reproject_3d_coord(
        coord_3d: Coord3D,
        transformer: Transformer,
) -> Coord3D:
    x, y, z = coord_3d
    lon, lat = transformer.transform(x, y)
    return float(lon), float(lat), 0  # z
    # leave z out as that is some height above water. the anchor is always at min, so we can always adapt z as we wish


def reproject_geometry(
        geom: BaseGeometry,
        transformer: Transformer,
) -> BaseGeometry:
    return transform(transformer.transform, geom)


def _to_json_coords(obj: Any) -> Any:
    """
    Recursively convert Shapely / GeoJSON coordinate structures
    to JSON-safe lists of floats.
    """
    if isinstance(obj, tuple):
        return [_to_json_coords(v) for v in obj]
    if isinstance(obj, list):
        return [_to_json_coords(v) for v in obj]
    if isinstance(obj, (int, float)):
        return float(obj)
    return obj


def geometry_for_transport(geom: BaseGeometry, transformer: Transformer) -> GeoJSONGeometry:
    """
    Convert a Shapely geometry into a JSON-safe GeoJSON geometry dict.
    """

    if transformer is not None:
        geom = reproject_geometry(geom, transformer)

    geo = geom.__geo_interface__
    return {
        "type": geo["type"],
        "coordinates": _to_json_coords(geo["coordinates"]),
    }


def transform_area_use_geom_for_transport(area_use: DistrictAreaUse, transformer: Transformer) -> dict:
    return {
        **area_use,
        "geometry": geometry_for_transport(area_use["geometry"], transformer),
    }


def transform_plot_geom_for_transport(plot: PlotData, transformer: Transformer) -> dict:
    return {
        **plot,
        "geometry": geometry_for_transport(plot["geometry"], transformer),
    }


def transform_building_geom_for_transport(build: BuildingData, transformer: Transformer) -> dict:
    return {
        **build,
        "geometry": geometry_for_transport(build["geometry"], transformer),
    }


def transform_node_coord_for_transport(node: GridNode | StreetNode, transformer: Transformer) -> dict:
    return {
        **node,
        "coord": reproject_coord(node["coord"], transformer),
    }


def transform_anchor_coord_for_transport(building_model: SurfaceBuilding3DModelData,
                                         transformer: Transformer) -> Building3DMeshData:
    return Building3DMeshData(
        id=building_model["id"],
        alkis_id=building_model["alkis_id"],
        raw_address=building_model["raw_address"],
        building_geometry=[Base3DGeometryTransportType(
            grouped_mesh=build_geo["grouped_mesh"],
            anchor=(reproject_3d_coord(build_geo["anchor"], transformer)),
            geometry=geometry_for_transport(build_geo["geometry"], transformer),
        ) for build_geo in building_model["building_geometry"]]
    )


def transform_clean_plot_geom_for_transport(
        clean_plot: CleanPlotData,
        transformer: Transformer
) -> CleanPlotDataTransportType:
    return CleanPlotDataTransportType(
        id=clean_plot["id"],
        meta=clean_plot["meta"],
        model=geometry_for_transport(clean_plot["model"], transformer),
        house_buildings=clean_plot["house_buildings"],
        auxiliary_buildings=clean_plot["auxiliary_buildings"],
    )


def transform_clean_buildings_for_transport(
        clean_building: CleanBuildingData,
        transformer: Transformer
) -> CleanBuildingDataTransportType:
    return CleanBuildingDataTransportType(
        id=clean_building["id"],
        meta=clean_building["meta"],
        model=Base3DGeometryTransportType(
            geometry=geometry_for_transport(clean_building["model"]["geometry"], transformer),
            anchor=reproject_3d_coord(clean_building["model"]["anchor"], transformer),
            grouped_mesh=clean_building["model"]["grouped_mesh"],
        ),
        surfaces=clean_building["surfaces"],
        volume=clean_building["volume"],
        solar=clean_building["solar"],
        front=clean_building["front"],
    )
