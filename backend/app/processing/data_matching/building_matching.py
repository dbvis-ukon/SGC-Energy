from collections import defaultdict

import geopandas as gpd
from matplotlib import pyplot as plt

from app.processing.caching.cache_helper import validate_cache, read_cached_files, write_cached_files, save_cache_hash, \
    dev_invalidate_cache_from_meta_file
from app.processing.data_matching.building_helper.model_3d_abstraction_helper import get_volume_data
from app.processing.data_matching.building_helper.model_3d_wall_proximity.footprint_proximity import ProximityIndex
from app.processing.data_matching.building_helper.model_3d_wall_proximity.wall_proximity import update_surfaces
from app.processing.data_matching.building_matching_helper import get_building_info_lookups, \
    get_heat_demand_lookups, get_clean_alkis_id, get_address_for_lookup, \
    get_building_heat_demand, get_building_info, get_plot_spatial_index, get_combined_solar_roofs, get_matching_plot, \
    get_alkis_address, apply_plot_addresses, \
    get_building_solar_potential
from app.processing.data_matching.cleaned_building_types import CleanBuildingData, CleanPlotData, PlotMetaData, \
    BuildingMetaData, HeatDemandReference
from app.processing.data_parsing.building_model.building_model_types import SurfaceBuilding3DModelData, \
    SurfaceCollection
from app.processing.data_parsing.heat_demand.heat_demand_types import HeatDemandData
from app.processing.data_parsing.photovoltaic_potential.pv_data_types import PvPotentialData, PvPotentialBaseData
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData
from app.processing.geo_helper import LOCALIZED_CRS

# Debug
DEBUG_FLAG: bool = False

CACHE_NAME = "matched_plot_data"
FILE_NAME_CLEAN_PLOTS = 'clean_plots'
FILE_NAME_CLEAN_BUILDINGS = 'clean_buildings'


def create_plot_matched_data(
        plots_data: list[PlotData],
        building_data: list[BuildingData],
        building_models: list[SurfaceBuilding3DModelData],
        heat_demand_data: list[HeatDemandData],
        pv_potential_data: list[PvPotentialData]
) -> tuple[list[CleanPlotData], list[CleanBuildingData]]:
    curr_clean_building_id = 0

    # building preparation
    clean_buildings: list[CleanBuildingData] = []
    building_info_lookup, building_info_address_lookup = get_building_info_lookups(building_data)
    heat_demand_lookup, heat_demand_address_lookup = get_heat_demand_lookups(heat_demand_data)

    # solar preparation
    pv_potential_by_id, data_for_pv_gdf, roofs_spatial_index = get_combined_solar_roofs(pv_potential_data)

    # Plot preparation
    plot_housing_map: dict[int, list[int]] = defaultdict(list)
    plot_auxil_map: dict[int, list[int]] = defaultdict(list)
    plots_spatial_index = get_plot_spatial_index(plots_data)

    # processing surfaces
    proximity_index = ProximityIndex()
    surface_lookup: dict[int, SurfaceCollection] = {}

    # we take the 3D models as base, since they make up the main visuals later, the rest is mostly matched via alkis_id
    for building_model in building_models:
        alkis_id = get_clean_alkis_id(building_model["alkis_id"])
        clean_address, address_for_lookup = get_address_for_lookup(building_model["raw_address"])
        full_building_geometries = building_model["building_geometry"]
        base_geom = full_building_geometries["geometry"]

        # Alkis and Address matching
        curr_building_info: BuildingData | None = get_building_info(alkis_id,
                                                                    address_for_lookup,
                                                                    building_info_lookup,
                                                                    building_info_address_lookup)
        curr_building_heat_demand: HeatDemandData | None = get_building_heat_demand(alkis_id,
                                                                                    address_for_lookup,
                                                                                    heat_demand_lookup,
                                                                                    heat_demand_address_lookup)
        curr_building_solar_potentials: list[PvPotentialData] = get_building_solar_potential(roofs_spatial_index,
                                                                                             base_geom,
                                                                                             pv_potential_by_id,
                                                                                             data_for_pv_gdf)

        if curr_building_info is None or curr_building_heat_demand is None or len(curr_building_solar_potentials) < 1:
            # if "-1" not in building_model["raw_address"]:
            #     # valid addresses that don't match.
            #     # Manual inspection found that many have been demolished or are under construction
            #     # data sources are snapshots of different years
            # print(
            #     f"Unmatched building model: {alkis_id}, {building_model["raw_address"]} \n"
            #     f"{"   No Alkis Building data \n" if curr_building_info is None else ""}"
            #     f"{"   No Heat Demand data" if curr_building_heat_demand is None else ""}"
            #     f"{"   No Pv Potential data" if len(curr_building_solar_potentials) < 1 else ""}"
            # )
            continue
            # missing crucial data for this building model, currently its mostly heat_demand that's missing!

        # print(alkis_id, address_for_lookup)
        # print(curr_building_info)
        # print(curr_building_heat_demand)
        # print(len(curr_building_solar_potentials))

        if clean_address["number"] == -1:
            clean_address = get_alkis_address(curr_building_info["raw_address"]) or clean_address

        best_fit_plot = get_matching_plot(plots_spatial_index, base_geom, plots_data)

        # Assertion: every building, no matter how small, has a unique plot, even if some edge cases span multiple!
        is_housing = curr_building_info["is_housing"]
        if is_housing:
            plot_housing_map[best_fit_plot["id"]].append(curr_clean_building_id)
        else:
            plot_auxil_map[best_fit_plot["id"]].append(curr_clean_building_id)

        curr_meta_data = BuildingMetaData(
            alkis_id=alkis_id,
            use=str(curr_building_info["building_use"]),
            address=clean_address,
            name=str(curr_building_info["name"]),
            descr=str(curr_building_info["description"]),
            usable_floor_area=curr_building_heat_demand["usable_floor_area"],
            floors=curr_building_heat_demand["floors"],
            iwu_size=curr_building_heat_demand["iwu_size"],
            iwu_age=curr_building_heat_demand["iwu_age"],
            heritage_protected=False,  # TODO: match heritage dataset once available
            heat_demand_ref=HeatDemandReference(
                q_h_year=curr_building_heat_demand["qh_kwh_a"],
                q_w_year=curr_building_heat_demand["qw_kwh_a"],
                q_outg_year=curr_building_heat_demand["qoutg_kwh"],
            ),
        )

        curr_solar_data: list[PvPotentialBaseData] = [
            {k: v for k, v in d.items() if k != "geometry"} for d in curr_building_solar_potentials
        ]

        # Preparing surface lookup and final volumes
        building_volume_data = get_volume_data(full_building_geometries, curr_clean_building_id)

        proximity_index.add_building(curr_clean_building_id, full_building_geometries)
        surface_lookup[curr_clean_building_id] = full_building_geometries["surfaces"]

        clean_building = CleanBuildingData(
            id=curr_clean_building_id,
            meta=curr_meta_data,
            model=full_building_geometries,
            surfaces={
                "base_area": 0, "wall_area": [], "roof_area": []
            },  # we update them later, in this loop we feed the lookup
            volume=building_volume_data,
            solar=curr_solar_data,
            front=None,
        )

        clean_buildings.append(clean_building)
        curr_clean_building_id += 1

    # finalize the lookup so we can now start updating the surfaces
    proximity_index.finalize()
    clean_buildings = update_surfaces(clean_buildings, surface_lookup, proximity_index)

    plot_ids = plot_housing_map.keys() | plot_auxil_map.keys()
    apply_plot_addresses(clean_buildings, [plot_housing_map[p] + plot_auxil_map[p] for p in plot_ids])

    clean_plot_data: list[CleanPlotData] = []

    for plot in plots_data:
        plot_meta_data = PlotMetaData(
            plot_id=plot["plot_identifier"],
            short_id=plot["short_id"],
            use=str(plot["area_use"]),
            name=str(plot["name"]),
            descr=str(plot["description"]),
        )

        curr_plot_id = len(clean_plot_data)

        clean_plot = CleanPlotData(
            id=curr_plot_id,
            meta=plot_meta_data,
            model=plot["geometry"],
            house_buildings=plot_housing_map[plot["id"]],
            auxiliary_buildings=plot_auxil_map[plot["id"]],
        )

        clean_plot_data.append(clean_plot)

    # Debug view
    if DEBUG_FLAG:
        gdf_debug_plots = gpd.GeoDataFrame(
            plots_data,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        building_data = []

        for b in clean_buildings:
            building_data.append({
                "id": b["id"],
                "geometry": b["model"]["geometry"],
            })

        gdf_debug_buildings = gpd.GeoDataFrame(
            building_data,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        fig, ax = plt.subplots(figsize=(20, 20))

        gdf_debug_buildings.plot(
            ax=ax,
            color="blue",
            edgecolor="black",
            alpha=0.4
        )

        gdf_debug_plots.plot(
            ax=ax,
            color="green",
            edgecolor="lightgreen",
            alpha=0.1
        )

        for _, b in gdf_debug_buildings.iterrows():
            midpoint = b.geometry.centroid
            ax.annotate(
                str(b["id"]),
                xy=(midpoint.x, midpoint.y),
                fontsize=10,
                ha="center",
                va="center",
                color="black"
            )

        plt.show()

    return clean_plot_data, clean_buildings


def load_plot_matched_data(
        plots_data: list[PlotData],
        building_data: list[BuildingData],
        building_models: list[SurfaceBuilding3DModelData],
        heat_demand_data: list[HeatDemandData],
        pv_potential_data: list[PvPotentialData]
) -> tuple[list[CleanPlotData], list[CleanBuildingData]]:
    # Derived data: no raw files. The cache is invalidated whenever the provided inputs change.
    input_params = {
        "plots_data": plots_data,
        "building_data": building_data,
        "building_models": building_models,
        "heat_demand_data": heat_demand_data,
        "pv_potential_data": pv_potential_data,
    }
    cache_file_names: list[str] = [FILE_NAME_CLEAN_PLOTS, FILE_NAME_CLEAN_BUILDINGS]

    is_valid, new_hash, new_meta = validate_cache(
        CACHE_NAME,
        cache_data_filenames=cache_file_names,
        input_params=input_params,
        store_input_params=False,  # inputs are full datasets – keep only the hash in the meta file
    )
    if is_valid:
        cached_data = read_cached_files(cache_file_names)
        clean_plots = cached_data[FILE_NAME_CLEAN_PLOTS]
        clean_buildings = cached_data[FILE_NAME_CLEAN_BUILDINGS]
    else:
        clean_plots, clean_buildings = create_plot_matched_data(
            plots_data, building_data, building_models, heat_demand_data, pv_potential_data
        )
        write_cached_files({
            FILE_NAME_CLEAN_PLOTS: clean_plots,
            FILE_NAME_CLEAN_BUILDINGS: clean_buildings,
        })
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return clean_plots, clean_buildings


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store, DataStore

    DEBUG_FLAG = True

    # prepare plot data so we can debug with a background map
    data_store: DataStore = get_data_store()
    data_store.load_all()

    curr_plots_data: list[PlotData] = get_data_store().plots_data
    curr_building_data: list[BuildingData] = get_data_store().building_data
    curr_building_models: list[SurfaceBuilding3DModelData] = get_data_store().building_models
    curr_heat_demand_data: list[HeatDemandData] = get_data_store().heat_demand
    curr_pv_potential_data: list[PvPotentialData] = get_data_store().pv_potential

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_plot_matched_data(curr_plots_data, curr_building_data, curr_building_models, curr_heat_demand_data,
                           curr_pv_potential_data)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
