from typing import NewType, TypedDict

HouseSpecId_int = NewType("HouseSpecId_int", int)

# map used for filtering the enp data headers and renaming them
ENP_TO_HOUSE_SPEC_KEY_MAP = {
    'strasse': 'address_street',  # mainly used for filtering
    'hausnummer': 'address_number',  # ^^
    'zusatz': 'address_addendum',  # ^^
    'is_main': 'is_main',  # ^^
    'is_denkmal': 'is_protected',
    'gebfunktio': 'building_use',  # ^^
    'grundfl': 'build_area',
    'wohnfl': 'living_area',
    'baujahr': 'year_of_construction',
    'stw_bheizt': "floors",
    'iwu_type': "iwu_building_type",
    'iwu_alter': "iwu_building_age_class",
    'solflaeche': 'pv_area',
    'pvleistung': 'pv_power',
    'ev': 'all_energy_consumption_pa',
    'strom_hs': 'power_consumption_pa'
}


class HouseSpecType(TypedDict):
    spec_id: HouseSpecId_int
    address_street: str
    address_number: int
    address_addendum: str
    is_protected: bool
    building_use: str
    build_area: float
    living_area: float
    year_of_construction: int
    floors: int
    iwu_building_type: str
    iwu_building_age_class: str
    all_energy_consumption_pa: float
    power_consumption_pa: float
    pv_area: float
    pv_power: float
