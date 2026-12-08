import re
from collections import defaultdict

import geopandas as gpd
import unicodedata
from geopandas.sindex import SpatialIndex
from shapely import union_all, MultiPolygon, make_valid
from shapely.geometry.base import BaseGeometry

from app.local_logging import PRINT_RESET, PRINT_ERR
from app.processing.data_matching.cleaned_building_types import AddressSource, CleanAddress, CleanBuildingData, \
    CombinedSolarRoofData
from app.processing.data_parsing.heat_demand.heat_demand_types import HeatDemandData
from app.processing.data_parsing.photovoltaic_potential.pv_data_types import PvPotentialData
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData
from app.processing.geo_helper import LOCALIZED_CRS

ALKIS_KNOWN_PREFIXES = ["DEBW_", "DEBWL"]
ALKIS_KNOWN_SUFFIXES = ["BL"]
ADDRESS_PATTERN = re.compile(r'^(.*?)[\s,]+(\d+)\s*([a-zA-Z]*)\s*$', re.IGNORECASE)
POLYGON_TOLERANCE = 0.01  # meters


def get_clean_alkis_id(alkis_id: str):
    # go through known prefixes and match the largest possible
    for prefix in sorted(ALKIS_KNOWN_PREFIXES, key=len, reverse=True):
        if alkis_id.startswith(prefix):
            alkis_id = alkis_id[len(prefix):]
            break
    for suffix in sorted(ALKIS_KNOWN_SUFFIXES, key=len, reverse=True):
        if alkis_id.endswith(suffix):
            alkis_id = alkis_id[:-len(suffix)]
            break
    return alkis_id


def get_clean_address(raw_address: str | None, source: AddressSource = "lod2") -> CleanAddress:
    clean_address = CleanAddress(
        street='',
        number=-1,
        addendum='',
        source="none",
    )

    # print(raw_address, type(raw_address))
    if raw_address is not None:

        # Split at semicolon if it exists
        parts = [p.strip() for p in raw_address.split(';', 1)]
        main = parts[0]
        # extra = parts[1] if len(parts) > 1 else ''

        # Match the main part using regex
        match = ADDRESS_PATTERN.match(main)
        # print(match)
        if match:
            street, number, addendum = match.groups()
            clean_address["street"] = street
            clean_address["number"] = int(number)
            # Combine the original addendum and anything after the semicolon
            # combined_addendum = ' '.join(filter(None, [addendum.strip(), extra.strip()]))
            clean_address["addendum"] = addendum
            clean_address["source"] = source

    # print(clean_address)
    return clean_address


# First valid address of ALKIS "lagebeztxt", None if it has none
def get_alkis_address(raw_address: str | None) -> CleanAddress | None:
    if raw_address is None:
        return None
    for part in raw_address.split(';'):
        clean_address = get_clean_address(part, "alkis")
        if len(clean_address["street"]) != 0 and clean_address["number"] != -1:
            return clean_address
    return None


# Buildings without address take the plot's address if the plot has exactly one
def apply_plot_addresses(clean_buildings: list[CleanBuildingData], plot_building_ids: list[list[int]]) -> None:
    by_id = {b["id"]: b for b in clean_buildings}
    for building_ids in plot_building_ids:
        addresses = {}
        for i in building_ids:
            a = by_id[i]["meta"]["address"]
            if a["source"] in ("lod2", "alkis"):
                addresses[(a["street"], a["number"], a["addendum"])] = a
        if len(addresses) != 1:
            continue
        plot_address = next(iter(addresses.values()))
        for i in building_ids:
            if by_id[i]["meta"]["address"]["source"] == "none":
                by_id[i]["meta"]["address"] = CleanAddress(**{**plot_address, "source": "plot"})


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


def get_address_for_lookup(raw_address: str) -> tuple[CleanAddress, str | None]:
    clean_address: CleanAddress = get_clean_address(raw_address, "lod2")

    if len(clean_address["street"]) != 0 and clean_address["number"] != -1:
        combined_address = get_combined_address(clean_address["street"],
                                                clean_address["number"],
                                                clean_address["addendum"])
        return clean_address, combined_address
    else:
        return clean_address, None


def get_building_info_lookups(building_data: list[BuildingData]) -> tuple[dict[str, BuildingData], dict[str, str]]:
    building_by_alkis: dict[str, BuildingData] = {}
    alkis_by_address: dict[str, str] = {}

    for building in building_data:
        clean_alkis_id = get_clean_alkis_id(building["alkis_id"])
        if clean_alkis_id in building_by_alkis.keys():
            # print(f"found duplicate id! {clean_alkis_id}")
            # print(building_by_alkis[clean_alkis_id])
            # print(building)
            if building_by_alkis[clean_alkis_id]["is_housing"] == False and building["is_housing"] == False:
                continue
                # escape hatch for uncritical/ unimportant buildings
            else:
                print(f"{PRINT_ERR} Found double identifier in building with housing {PRINT_RESET}")
        else:
            building_by_alkis[clean_alkis_id] = building

            # fallback, so we can address match if the alkis id assigned here isn't found naturally
            if building["raw_address"] is not None:
                for raw_address in building["raw_address"].split(';'):
                    clean_address = get_clean_address(raw_address, "alkis")
                    if len(clean_address["street"]) != 0 and clean_address["number"] != -1:
                        combined_address = get_combined_address(clean_address["street"],
                                                                clean_address["number"],
                                                                clean_address["addendum"])

                        alkis_by_address[combined_address] = clean_alkis_id

    return building_by_alkis, alkis_by_address


def get_heat_demand_lookups(heat_demand_data: list[HeatDemandData]) -> tuple[dict[str, HeatDemandData], dict[str, str]]:
    heat_demand_by_alkis: dict[str, HeatDemandData] = {}
    alkis_by_address: dict[str, str] = {}

    for heat_demand_datum in heat_demand_data:
        clean_alkis_id = get_clean_alkis_id(heat_demand_datum["raw_alkis_id"])
        if clean_alkis_id in heat_demand_by_alkis.keys():
            # print(f"found duplicate id! {clean_alkis_id}")
            # print(heat_demand_by_alkis[clean_alkis_id])
            # print(heat_demand_datum)

            print(f"{PRINT_ERR} Found double identifier in heat_demand_data {PRINT_RESET}")
        else:
            heat_demand_by_alkis[clean_alkis_id] = heat_demand_datum

            # street may have an empty string with one whitespace character, while the number might be 0
            if len(heat_demand_datum["address_street"].strip()) != 0 and heat_demand_datum["address_number"] > 0:
                combined_address = get_combined_address(heat_demand_datum["address_street"],
                                                        heat_demand_datum["address_number"],
                                                        heat_demand_datum["address_addendum"])
                alkis_by_address[combined_address] = clean_alkis_id
            else:
                continue
                # no proper address body to match by

    return heat_demand_by_alkis, alkis_by_address


def get_building_info(
        curr_alkis_id: str,
        address_for_lookup: str | None,
        building_info_lookup: dict[str, BuildingData],
        building_info_address_lookup: dict[str, str]
) -> BuildingData | None:
    if curr_alkis_id in building_info_lookup:
        return building_info_lookup[curr_alkis_id]
    else:
        # try address matching
        if address_for_lookup is not None and address_for_lookup in building_info_address_lookup:
            return building_info_lookup[building_info_address_lookup[address_for_lookup]]
        else:
            return None


def get_building_heat_demand(
        curr_alkis_id: str,
        address_for_lookup: str | None,
        heat_demand_lookup: dict[str, HeatDemandData],
        heat_demand_address_lookup: dict[str, str]
) -> HeatDemandData | None:
    if curr_alkis_id in heat_demand_lookup:
        return heat_demand_lookup[curr_alkis_id]
    else:
        # try address matching
        if address_for_lookup is not None and address_for_lookup in heat_demand_address_lookup:
            return heat_demand_lookup[heat_demand_address_lookup[address_for_lookup]]
        else:
            return None


def get_plot_spatial_index(
        plots_data: list[PlotData],
) -> SpatialIndex:
    plots_gdf = gpd.GeoDataFrame(
        plots_data,
        geometry="geometry",
        crs=LOCALIZED_CRS
    )
    return plots_gdf.sindex


def get_matching_plot(
        plot_sindex: SpatialIndex,
        curr_geom: BaseGeometry,
        plots_data: list[PlotData],
) -> PlotData:
    # candidate building_helper via spatial index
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
    # these are special cases where the building overlaps multiple building_helper, still we assign exactly 1!

    return best_fit_plot


def get_combined_solar_roofs(
        pv_potential_data: list[PvPotentialData]
) -> tuple[dict[int, PvPotentialData], list[CombinedSolarRoofData], SpatialIndex]:
    pv_potential_by_id: dict[int, PvPotentialData] = {}
    building_to_potential_lookup: dict[int, list[int]] = defaultdict(list)
    data_for_pv_gdf: list[CombinedSolarRoofData] = []

    disconnected_merged_geom_ids: set[int] = set()

    for roof in pv_potential_data:
        if roof["roof_segment_id"] == -1:
            continue
        curr_roof_id = roof["id"]
        pv_potential_by_id[curr_roof_id] = roof

        building_to_potential_lookup[roof["common_building_id"]].append(curr_roof_id)

    for curr_building_id, pv_potential_ids in building_to_potential_lookup.items():

        geoms: list[BaseGeometry] = []
        for pv_id in pv_potential_ids:
            geoms.append(make_valid(pv_potential_by_id[pv_id]["geometry"]))

        merged_geom = union_all([g.buffer(POLYGON_TOLERANCE) for g in geoms]).buffer(-POLYGON_TOLERANCE)

        if isinstance(merged_geom, MultiPolygon):
            # this is expected, see comment below
            # print(f"{PRINT_WARN} Warning: result has {len(merged_geom.geoms)} separate parts {PRINT_RESET}")
            disconnected_merged_geom_ids.add(len(data_for_pv_gdf))

        data_for_pv_gdf.append({
            "common_building_id": curr_building_id,
            "roof_ids": pv_potential_ids,
            "geometry": merged_geom,
        })

    roofs_gdf = gpd.GeoDataFrame(
        data_for_pv_gdf,
        geometry="geometry",
        crs=LOCALIZED_CRS
    )
    roofs_spatial_index: SpatialIndex = roofs_gdf.sindex

    # INFO: the solar data is very limited with its polygons, having larger gaps where no panels can fit...
    #   so we have, even in out per building merged geoms, large holes, but still match with the spatial index!

    # fig, ax = plt.subplots(figsize=(20, 20))
    #
    # roofs_gdf.plot(
    #     ax=ax,
    #     color="blue",
    #     edgecolor="black",
    #     alpha=0.4
    # )
    #
    # for idx, b in roofs_gdf.iterrows():
    #     if idx in disconnected_merged_geom_ids:
    #         midpoint = b.geometry.centroid
    #         ax.annotate(
    #             str(b["common_building_id"]),
    #             xy=(midpoint.x, midpoint.y),
    #             fontsize=10,
    #             ha="center",
    #             va="center",
    #             color="black"
    #         )
    #
    # plt.show()

    return pv_potential_by_id, data_for_pv_gdf, roofs_spatial_index


def get_building_solar_potential(
        roofs_spatial_index: SpatialIndex,
        curr_geom: BaseGeometry,
        pv_potential_by_id: dict[int, PvPotentialData],
        data_for_pv_gdf: list[CombinedSolarRoofData]
) -> list[PvPotentialData]:
    building_roof_candidates = roofs_spatial_index.query(curr_geom, predicate="intersects")
    # print(len(building_roof_candidates))

    if len(building_roof_candidates) == 0:
        return []

    best_fit_building_roof_id = -1
    best_fit_building_roof_overlap_area = 0

    for idx in building_roof_candidates:
        curr_candidate = data_for_pv_gdf[idx]  # use the id but on the original building data
        candidate_geom = curr_candidate["geometry"]  # same as building_gdf.geometry.iloc[idx] but faster
        overlap_area = curr_geom.intersection(candidate_geom).area

        # if the intersection is just point like, so a common coordinate at the border
        if overlap_area == 0:
            continue

        if overlap_area > best_fit_building_roof_overlap_area:
            best_fit_building_roof_overlap_area = overlap_area
            best_fit_building_roof_id = idx

    result: list[PvPotentialData] = []
    for pv_potential_id in data_for_pv_gdf[best_fit_building_roof_id]["roof_ids"]:
        result.append(pv_potential_by_id[pv_potential_id])

    return result
