from typing import Optional

from app.local_logging import PRINT_SUCC, PRINT_RESET
from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge, \
    BuildingToStreetNodeLookup
from app.processing.data_graph_simplification.simple_streets import load_simplified_street_network_data
from app.processing.data_matching.building_helper.building_front import update_fronts
from app.processing.data_matching.building_matching import load_plot_matched_data
from app.processing.data_matching.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.boundary.boundary_parser import load_boundary_data
from app.processing.data_parsing.boundary.boundary_types import BaseBoundaryType, BoundaryData
from app.processing.data_parsing.building_model.building_model_parser import load_3d_model_data
from app.processing.data_parsing.building_model.building_model_types import SurfaceBuilding3DModelData
from app.processing.data_parsing.grid.grid_parser import load_grid
from app.processing.data_parsing.grid.grid_types.graph_types import GridEdge, GridNode, CableType
from app.processing.data_parsing.heat_demand.heat_demand_parser import load_heat_demand
from app.processing.data_parsing.heat_demand.heat_demand_types import HeatDemandData
from app.processing.data_parsing.osm.osm_graph_types import OSMNode, OSMEdge
from app.processing.data_parsing.osm.osm_parser import load_osm_data
from app.processing.data_parsing.photovoltaic_potential.pv_data_parser import load_pv_potential
from app.processing.data_parsing.photovoltaic_potential.pv_data_types import PvPotentialData
from app.processing.data_parsing.plots.plot_parser import load_plots
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData, DistrictAreaUse
from app.processing.data_parsing.tabula.tabula_parser import load_tabula
from app.processing.data_parsing.tabula.tabula_types import TabulaBuildingData


class DataStore:
    def __init__(self):
        self.boundary: BoundaryData

        self.district_area_use: list[DistrictAreaUse] = []
        self.plots_data: list[PlotData] = []
        self.building_data: list[BuildingData] = []  # kinda obsolete because of the models, but we keep it
        self.building_models: list[SurfaceBuilding3DModelData] = []

        self.heat_demand: list[HeatDemandData] = []
        self.pv_potential: list[PvPotentialData] = []
        self.tabula_data: list[TabulaBuildingData] = []

        self.clean_plot_data: list[CleanPlotData] = []
        self.clean_building_data: list[CleanBuildingData] = []

        self.osm_nodes: list[OSMNode] = []
        self.osm_edges: list[OSMEdge] = []

        self.simple_street_nodes: list[StreetNode] = []
        self.simple_street_edges: list[StreetEdge] = []
        self.clean_building_to_simple_street_node: BuildingToStreetNodeLookup = {}

        self.grid_nodes: list[GridNode] = []
        self.grid_edges: list[GridEdge] = []
        self.grid_cable_types: list[CableType] = []

    def load_all(self, quarter: Optional[BaseBoundaryType] = None):
        self.boundary = load_boundary_data(quarter)

        # Parsing just reads in the data and may limit/filter it to the current quarter

        # Plot and Building-specific data
        self.district_area_use, self.plots_data, self.building_data = load_plots(self.boundary)

        self.building_models = load_3d_model_data(self.boundary, self.plots_data, self.building_data)

        self.heat_demand = load_heat_demand()  # no boundary needed it's just a table with ALKIS ids
        self.pv_potential = load_pv_potential(self.boundary)
        self.tabula_data = load_tabula()  # no boundary needed, it's a typology table

        # here we now match all different sources to get clean outputs for the DB
        (self.clean_plot_data,
         self.clean_building_data) = load_plot_matched_data(self.plots_data,
                                                            self.building_data,
                                                            self.building_models,
                                                            self.heat_demand,
                                                            self.pv_potential)

        # (Street-) Network data, same as before here we just parse/read
        (self.osm_nodes,
         self.osm_edges) = load_osm_data(self.boundary, self.clean_plot_data, self.clean_building_data)

        self.clean_building_data = update_fronts(self.clean_building_data, self.osm_nodes, self.osm_edges)

        # Here we filter and retouch the network for further usage
        (self.simple_street_nodes,
         self.simple_street_edges,
         self.clean_building_to_simple_street_node) = load_simplified_street_network_data(self.clean_plot_data,
                                                                                          self.clean_building_data,
                                                                                          self.osm_nodes,
                                                                                          self.osm_edges)

        # TODO: don't use this in future iterations as we are not guaranteed to have this data
        # Grid data (special case)
        (self.grid_nodes,
         self.grid_edges,
         self.grid_cable_types) = load_grid(self.clean_plot_data, self.clean_building_data)

        print(f"{PRINT_SUCC}[DataStore] Done parsing and loading data{PRINT_RESET}")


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
