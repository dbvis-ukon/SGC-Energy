import re
from collections import defaultdict
from operator import itemgetter

import geopandas as gpd
import unicodedata
from geopandas.sindex import SpatialIndex
from shapely.geometry.base import BaseGeometry

from app.processing.data_matching.plots.cleaned_building_types import CleanAddress, CleanBuildingData, BuildingMetaData, \
    CleanPlotData, PlotMetaData
from app.processing.data_matching.plots.model_3d_abstraction_helper import get_volume_data, convert_surfaces
from app.processing.data_parsing import LOCALIZED_CRS
from app.processing.data_parsing.building_model.building_model_types import SurfaceBuilding3DModelData
from app.processing.data_parsing.house_spec.house_spec_types import HouseSpecType
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData

ADDRESS_PATTERN = re.compile(r'^(.*?)[\s,]+(\d+)\s*([a-zA-Z]*)\s*$', re.IGNORECASE)


def get_matching_plot(
        plot_sindex: SpatialIndex,
        curr_geom: BaseGeometry,
        plots_data: list[PlotData],
) -> PlotData:
    # candidate plots via spatial index
    plot_candidates = plot_sindex.query(curr_geom, predicate="intersects")

    best_fit_plot_id = -1
    best_fit_plot_overlap_area = 0

    for idx in plot_candidates:

        # get the current overlap area of the plot in question
        curr_candidate = plots_data[idx]  # use the id but on the original building data
        candidate_geom = curr_candidate["geometry"]  # same as building_gdf.geometry.iloc[idx] but faster
        # plot_geom = plots_gdf.geometry.iloc[idx]
        overlap_area = curr_geom.intersection(candidate_geom).area

        if overlap_area == 0:
            continue

        if overlap_area > best_fit_plot_overlap_area:
            best_fit_plot_overlap_area = overlap_area
            best_fit_plot_id = idx

    best_fit_plot = plots_data[best_fit_plot_id]
    relative_plot_overlap = best_fit_plot_overlap_area / curr_geom.area
    # if relative_plot_overlap < 0.5:
    # these are special cases where the building overlaps multiple plots, still we assign exactly 1!

    return best_fit_plot


def get_matching_building(
        building_sindex: SpatialIndex,
        curr_geom: BaseGeometry,
        building_data: list[BuildingData]
) -> BuildingData | None:
    building_candidates = building_sindex.query(curr_geom, predicate="intersects")
    # print(len(building_candidates))

    best_fit_building_id = -1
    best_fit_building_house_flag = False
    best_fit_building_overlap_area = 0

    for idx in building_candidates:
        curr_candidate = building_data[idx]  # use the id but on the original building data
        candidate_geom = curr_candidate["geometry"]  # same as building_gdf.geometry.iloc[idx] but faster
        overlap_area = curr_geom.intersection(candidate_geom).area

        if overlap_area == 0:
            continue

        is_better_overlap = overlap_area > best_fit_building_overlap_area
        is_housing_upgrade = curr_candidate["is_housing"] and not best_fit_building_house_flag
        is_housing_same = curr_candidate["is_housing"] == best_fit_building_house_flag

        if is_housing_upgrade or (is_better_overlap and is_housing_same):
            best_fit_building_overlap_area = overlap_area
            best_fit_building_id = idx
            best_fit_building_house_flag = curr_candidate["is_housing"]

    best_fit_building = building_data[best_fit_building_id]
    relative_building_overlap = best_fit_building_overlap_area / curr_geom.area
    if relative_building_overlap < 0.5:
        return None  # skip them since they don't have any corresponding building and are probably artifacts

    return best_fit_building


def get_combined_address(street: str, number: int, addendum: str) -> str:
    def normalize(s: str) -> str:
        s = s.lower()
        s = s.replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
        s = unicodedata.normalize("NFKD", s)
        s = s.encode("ascii", "ignore").decode("ascii")  # drop remaining non-ascii
        s = s.strip().replace(" ", "_")
        return s

    parts = [normalize(street)]
    if number != -1:
        parts.append(str(number))
    if addendum and addendum.strip():
        parts.append(normalize(addendum))

    return "_".join(parts)


def get_matching_house_specs(raw_address: str, house_spec_lookup: dict[str, list[int]]) -> tuple[
    int, CleanAddress]:
    cleaned_address: CleanAddress = clean_raw_address(raw_address)
    street, number, addendum = itemgetter("street", "number", "addendum")(cleaned_address)
    combined_address = get_combined_address(street, number, addendum)

    best_fit_house_spec_id = -1  # default value
    if number != -1:
        print(combined_address)
        found_id = house_spec_lookup.get(combined_address)
        if found_id is not None and len(found_id) >= 1:
            best_fit_house_spec_id = found_id[0]
        # else:
        #    print(combined_address)

    return best_fit_house_spec_id, cleaned_address


def clean_raw_address(raw_address: str):
    clean_address = CleanAddress(
        street='',
        number=-1,
        addendum=''
    )

    # print(raw_address)
    if raw_address is not None or type(raw_address) is not str:

        # Split at semicolon if it exists
        parts = [p.strip() for p in raw_address.split(';', 1)]
        main = parts[0]
        # extra = parts[1] if len(parts) > 1 else ''

        # Match the main part using regex
        match = ADDRESS_PATTERN.match(main)
        if match:
            street, number, addendum = match.groups()
            clean_address["street"] = street
            clean_address["number"] = int(number)
            # Combine the original addendum and anything after the semicolon
            # combined_addendum = ' '.join(filter(None, [addendum.strip(), extra.strip()]))
            clean_address["addendum"] = addendum

    return clean_address


def match_data(
        plots_data: list[PlotData],
        building_data: list[BuildingData],
        building_models: list[SurfaceBuilding3DModelData],
        house_spec_data: list[HouseSpecType],
) -> tuple[list[CleanPlotData], list[CleanBuildingData]]:
    curr_clean_building_id = 0
    clean_buildings: list[CleanBuildingData] = []
    plot_housing_map: dict[int, list[int]] = defaultdict(list)
    plot_auxil_map: dict[int, list[int]] = defaultdict(list)

    plots_gdf = gpd.GeoDataFrame(
        plots_data,
        geometry="geometry",
        crs=LOCALIZED_CRS
    )
    plot_sindex = plots_gdf.sindex

    building_gdf = gpd.GeoDataFrame(
        building_data,
        geometry="geometry",
        crs=LOCALIZED_CRS
    )
    building_sindex: SpatialIndex = building_gdf.sindex

    house_spec_lookup: dict[str, list[int]] = defaultdict(list)
    for idx, house in enumerate(house_spec_data):
        combined_address = get_combined_address(house["address_street"],
                                                house["address_number"],
                                                house["address_addendum"])
        print(combined_address)
        house_spec_lookup[combined_address].append(idx)

    for idxs in house_spec_lookup.values():
        if len(idxs) != 1:
            print("matched same address multiple times")

    # print(house_spec_lookup.keys())
    found_house_spec_ids = set()

    # we take the 3D models as base, since they make up the main visuals later
    for building_model in building_models:
        model_building_group = building_model["building_geometry"]

        if len(model_building_group) <= 0:
            print("Building model has no geometry")
            continue

        for model_building in model_building_group:
            geom = model_building["geometry"]

            best_fit_plot = get_matching_plot(plot_sindex, geom, plots_data)
            best_fit_building = get_matching_building(building_sindex, geom, building_data)

            if best_fit_building is None:
                print("skipped geom with no matching building")
                continue  # only buildings might not match, but each building always has one plot under it!

            best_fit_house_spec_id, clean_address = get_matching_house_specs(str(best_fit_building["raw_address"]),
                                                                             house_spec_lookup)
            found_house_spec_ids.add(best_fit_house_spec_id)
            # print(best_fit_house_spec_id)

            curr_meta_data = BuildingMetaData(
                old_id=best_fit_building["old_identifier"],
                use=str(best_fit_building["building_use"]),
                address=clean_address,
                is_protected=bool(house_spec_data[best_fit_house_spec_id][
                                      "is_protected"] if best_fit_house_spec_id != -1 else False),
                build_year=house_spec_data[best_fit_house_spec_id][
                    "year_of_construction"] if best_fit_house_spec_id != -1 else -1,
                name=str(best_fit_building["name"]),
                descr=str(best_fit_building["description"]),
                living_area=house_spec_data[best_fit_house_spec_id][
                    "living_area"] if best_fit_house_spec_id != -1 else -1,
                floors=house_spec_data[best_fit_house_spec_id][
                    "floors"] if best_fit_house_spec_id != -1 else -1,
                iwu_type=str(house_spec_data[best_fit_house_spec_id][
                                 "iwu_building_type"] if best_fit_house_spec_id != -1 else ""),
                iwu_age_class=str(house_spec_data[best_fit_house_spec_id][
                                      "iwu_building_age_class"] if best_fit_house_spec_id != -1 else ""),
            )

            building_volume_data = get_volume_data(model_building)
            # print(building_volume_data)
            # print(curr_meta_data)

            # TODO: here we want to extract all surfaces with their bounding box to create a lookup.
            #  then in a second iteration we can fill this cleaned info in easily!

            clean_building = CleanBuildingData(
                id=curr_clean_building_id,
                meta=curr_meta_data,
                model=model_building,
                surfaces=convert_surfaces(model_building),
                volume=building_volume_data
            )

            clean_buildings.append(clean_building)

            is_housing = best_fit_building["is_housing"]
            if is_housing:
                plot_housing_map[best_fit_plot["id"]].append(curr_clean_building_id)
            else:
                plot_auxil_map[best_fit_plot["id"]].append(curr_clean_building_id)
            curr_clean_building_id += 1

            # Assertion: every building, no matter how small, has a unique plot, even if some edge cases span multiple!

    no_match_ids = set([x[0] for x in house_spec_lookup.values()]).difference(found_house_spec_ids)
    print(len(house_spec_lookup))
    print(len(no_match_ids))
    for idx in no_match_ids:
        print(house_spec_data[idx])

    clean_plot_data: list[CleanPlotData] = []

    for plot in plots_data:
        plot_meta_data = PlotMetaData(
            old_id=plot["old_identifier"],
            plot_id=plot["plot_identifier"],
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

    return clean_plot_data, clean_buildings
