import math

from app.processing.data_parsing.heat_demand.heat_demand_types import YEAR_RANGE_TO_CLASS_MAPPING, \
    GEMOD_TO_IWU_SIZE_MAPPING


def get_iwu_size(gemod_building_type: str) -> str | None:
    return GEMOD_TO_IWU_SIZE_MAPPING.get(gemod_building_type)


def get_iwu_age(construction_period: str) -> str | None:
    return YEAR_RANGE_TO_CLASS_MAPPING.get(construction_period)


def get_floor_approx(usable_floor_area: float, base_area: float) -> int:
    if base_area <= 0 or math.isnan(base_area) or math.isnan(usable_floor_area):
        return 1
    return max(1, round(usable_floor_area / base_area))
