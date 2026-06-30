from typing import Optional

import geopandas as gpd
from pyproj import Transformer

from app.data_models.transport_types import BuildingTransportType, CleanPlotDataTransportType, \
    CleanBuildingDataTransportType
from app.processing.data_matching.plots.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.building_model.building_model_types import SurfaceBuilding3DModelData
from app.processing.data_parsing.grid.grid_types.graph_types import GridEdge, GridNode, CableType
from app.processing.data_parsing.house_spec.house_spec_types import HouseSpecType
from app.processing.data_parsing.osm.osm_graph_types import OSMNode, OSMEdge
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData, DistrictAreaUse
from app.processing.store.geometry_helper import transform_plot_geom_for_transport, \
    transform_building_geom_for_transport, transform_node_coord_for_transport, transform_area_use_geom_for_transport, \
    transform_anchor_coord_for_transport, \
    transform_clean_plot_geom_for_transport, transform_clean_buildings_for_transport


class DataStore:
    def __init__(self):
        self.boundary: Optional[gpd.GeoDataFrame] = None

        self.district_area_use: list[DistrictAreaUse] = []
        self.plots_data: list[PlotData] = []
        self.building_data: list[BuildingData] = []
        self.building_models: list[SurfaceBuilding3DModelData] = []

        self.house_specs: list[HouseSpecType] = []

        self.osm_nodes: list[OSMNode] = []
        self.osm_edges: list[OSMEdge] = []

        self.grid_nodes: list[GridNode] = []
        self.grid_edges: list[GridEdge] = []
        self.grid_cable_types: list[CableType] = []

        self.clean_plot_data: list[CleanPlotData] = []
        self.clean_building_data: list[CleanBuildingData] = []

        # Cached transport views (lazy)
        self._district_area_use_transport: Optional[list[dict]] = None
        self._plots_transport: Optional[list[dict]] = None
        self._buildings_transport: Optional[list[dict]] = None
        self._building_models_transport: Optional[BuildingTransportType] = None
        self._grid_nodes_transport: Optional[list[dict]] = None
        self._cleaned_plot_data_transport: Optional[list[CleanPlotDataTransportType]] = None
        self._cleaned_building_data_transport: Optional[list[CleanBuildingDataTransportType]] = None

        # helper
        self._transformer = None

    def load_all(self):
        print("[DataStore] no data loaded")

        # self.boundary = load_boundary_data()
        #
        # # Plot and Building data
        # (self.district_area_use,
        #  self.plots_data,
        #  self.building_data) = load_plots(self.boundary)
        #
        # self.building_models = load_3d_model_data(self.boundary, self.plots_data, self.building_data)
        #
        # self.house_specs = load_house_specs()
        #
        # # Graph data
        # (self.osm_nodes,
        #  self.osm_edges) = load_osm_data(self.boundary, self.plots_data, self.building_data)
        #
        # (self.grid_nodes,
        #  self.grid_edges,
        #  self.grid_cable_types) = load_grid(self.plots_data, self.building_data)
        #
        # (self.clean_plot_data,
        #  self.clean_building_data) = load_plot_matched_data(self.plots_data,
        #                                                     self.building_data,
        #                                                     self.building_models,
        #                                                     self.house_specs)
        #
        # # Invalidate all cached projections after reload!
        # self._district_area_use_transport = None
        # self._plots_transport = None
        # self._buildings_transport = None
        # self._building_models_transport = None
        # self._grid_nodes_transport = None
        # self._cleaned_plot_data_transport = None
        # self._cleaned_building_data_transport = None
        #
        # self._transformer = make_transformer(LOCALIZED_CRS, WGS84_CRS)

        # print(f"{PRINT_SUCC}[DataStore] Done loading data{PRINT_RESET}")

    # lazy accessors for http endpoints (project only on demand but cache the result here in the store!)
    def get_area_use_for_transport(self, transformer: Transformer | None = None) -> list[dict]:
        if transformer is None:
            if self._transformer is None:
                raise RuntimeError("No transformer available on DataStore")
            transformer = self._transformer

        # only use cache when using the default transformer
        if transformer is self._transformer:
            if self._district_area_use_transport is None:
                # recalculate
                self._district_area_use_transport = [transform_area_use_geom_for_transport(au, transformer)
                                                     for au in self.district_area_use
                                                     ]
            return self._district_area_use_transport

        # Non-default transformer -> no caching
        return [transform_area_use_geom_for_transport(au, transformer) for au in self.district_area_use]

    def get_plots_for_transport(self, transformer: Transformer | None = None) -> list[dict]:
        if transformer is None:
            if self._transformer is None:
                raise RuntimeError("No transformer available on DataStore")
            transformer = self._transformer

        # only use cache when using the default transformer
        if transformer is self._transformer:
            if self._plots_transport is None:
                # recalculate
                self._plots_transport = [transform_plot_geom_for_transport(p, transformer)
                                         for p in self.plots_data
                                         ]
            return self._plots_transport

        # Non-default transformer -> no caching
        return [transform_plot_geom_for_transport(p, transformer) for p in self.plots_data]

    def get_buildings_for_transport(self, transformer: Transformer | None = None) -> list[dict]:
        if transformer is None:
            if self._transformer is None:
                raise RuntimeError("No transformer available on DataStore")
            transformer = self._transformer

        # only use cache when using the default transformer
        if transformer is self._transformer:
            if self._buildings_transport is None:
                # recalculate
                self._buildings_transport = [transform_building_geom_for_transport(b, transformer)
                                             for b in self.building_data
                                             ]
            return self._buildings_transport

        # Non-default transformer -> no caching
        return [transform_building_geom_for_transport(b, transformer) for b in self.building_data]

    def get_grid_nodes_for_transport(self, transformer: Transformer | None = None) -> list[dict]:
        if transformer is None:
            if self._transformer is None:
                raise RuntimeError("No transformer available on DataStore")
            transformer = self._transformer

        # only use cache when using the default transformer
        if transformer is self._transformer:
            if self._grid_nodes_transport is None:
                # recalculate
                self._grid_nodes_transport = [transform_node_coord_for_transport(n, transformer)
                                              for n in self.grid_nodes
                                              ]
            return self._grid_nodes_transport

        # Non-default transformer -> no caching
        return [transform_node_coord_for_transport(n, transformer) for n in self.grid_nodes]

    def get_building_models_for_transport(self, transformer: Transformer | None = None) -> BuildingTransportType:
        if transformer is None:
            if self._transformer is None:
                raise RuntimeError("No transformer available on DataStore")
            transformer = self._transformer

        # only use cache when using the default transformer
        if transformer is self._transformer:
            if self._building_models_transport is None:
                # recalculate
                self._building_models_transport = BuildingTransportType(
                    building_models=[transform_anchor_coord_for_transport(b3d, transformer)
                                     for b3d in self.building_models
                                     ]
                )
            return self._building_models_transport

        # Non-default transformer -> no caching
        return BuildingTransportType(
            building_models=[transform_anchor_coord_for_transport(b3d, transformer)
                             for b3d in self.building_models
                             ]
        )

    def get_cleaned_data_for_transport(
            self,
            transformer: Transformer | None = None
    ) -> tuple[list[CleanPlotDataTransportType], list[CleanBuildingDataTransportType]]:
        if transformer is None:
            if self._transformer is None:
                raise RuntimeError("No transformer available on DataStore")
            transformer = self._transformer

        if transformer is self._transformer:
            if self._cleaned_plot_data_transport is None or transformer is not self._transformer:
                # recalculate
                self._cleaned_plot_data_transport = [transform_clean_plot_geom_for_transport(cp, transformer)
                                                     for cp in self.clean_plot_data
                                                     ]

            if self._cleaned_building_data_transport is None or transformer is not self._transformer:
                # recalculate
                self._cleaned_building_data_transport = [transform_clean_buildings_for_transport(cb, transformer)
                                                         for cb in self.clean_building_data
                                                         ]
            return self._cleaned_plot_data_transport, self._cleaned_building_data_transport

        # Non-default transformer -> no caching
        return [transform_clean_plot_geom_for_transport(cp, transformer) for cp in self.clean_plot_data], [
            transform_clean_buildings_for_transport(cb, transformer) for cb in self.clean_building_data]


# Hidden singleton instance
_data_store_instance: Optional[DataStore] = None


# Global Accessor, so we guarantee the singleton behavior for the store
def get_data_store() -> DataStore:
    global _data_store_instance
    if _data_store_instance is None:
        print("[DataStore] Creating Instance")
        _data_store_instance = DataStore()
    return _data_store_instance


if __name__ == "__main__":
    import time

    DEBUG_FLAG = True

    # dev_invalidate_cache_from_meta_file(GRID_CACHE_NAME)

    start = time.time()
    data_store = get_data_store()
    data_store.load_all()
    print("[Dev] Finished loading DataStore")

    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
