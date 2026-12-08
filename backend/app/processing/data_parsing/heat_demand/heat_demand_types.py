from typing import TypedDict, Optional


class HeatDemandData(TypedDict):
    id: int
    raw_alkis_id: str
    address_street: str
    address_number: int
    address_addendum: str

    gemod_building_type: str  # raw, e.g. "EFH"
    construction_period: str  # raw, e.g. "1958_1968", provider-estimated from Zensus
    build_area: float

    usable_floor_area: float  # A_N per GEG / DIN 4108-6, maps to A_use in opt
    qh_kwh_a: float
    qw_kwh_a: float
    qoutg_kwh: float

    floors: int
    iwu_size: Optional[str]  # SFH | TH | MFH | AB
    iwu_age: Optional[str]  # A - K


HEAT_DEMAND_CSV_KEY_MAPPING = {

    # ALKIS id, used later for matching with building models
    "Alkis Id": "raw_alkis_id",

    # Straßenname der zugeordneten Adresse
    "Stn": "address_street",

    # Hausnummer der zugeordneten Adresse
    "Hnr": "address_number",

    # Hausnummernzusatz der zugeordneten Adresse
    "Adz": "address_addendum",

    # Energetischer Gebäudetyp nach der Typologie des ifeu Gebäudemodells GEMOD
    "Gebtyp gem": "gemod_building_type",

    # Wahrscheinlichste Gebäudealtersklasse abgeleitet aus dem 100m-ZENSUS-Raster
    "Gebalter t": "construction_period",

    # Bruttogrundfläche des Gebäudes. [m²]
    "Grundfl m2": "build_area",

    # Energetische Nutzfläche AN berechnet aus dem Gebäudevolumen in Anlehnung an
    # das Gebäudeenergiegesetz bzw. die DIN 4108-6. [m²]
    "Energief m": "usable_floor_area",

    # Simulierter Nutzenergiebedarf zur Versorgung des Gebäudes mit Raumwärme
    # nach dem Monatsbilanzverfahren wenn verfügbar, ansonsten nach dem
    # Energiekennzahlenverfahren. Das Monatsbilanzverfahren ist nur für
    # Wohngebäude verfügbar, ansonsten ist diese Spalte mit Werten aus dem
    # Energiekennzahlverfahren gefüllt. [kWh/a]
    "Qh kwh a": "qh_kwh_a",

    # Simulierter Nutzwärmebedarf zur Versorgung des Gebäudes mit Warmwasser im
    # Basisjahr. [kWh/a]
    "Qw kwh a": "qw_kwh_a",

    # Summe aus Heizwärme und Brauchwarmwasser umgerechnet als
    # Erzeugernutzwärmeabgabe [kWh/a]. Für den Nutzenergiebedarf Heizwärme wird
    # die Spalte „Nutzenergiebedarf Heizwärme“ benutzt, d.h. bei Wohngebäuden
    # wird das Monatsbilanzverfahren bevorzugt, bei Nichtwohngebäuden wird
    # Energiekennzahlenverfahren genutzt. Zur Umrechnung von Nutzenergie auf
    # Erzeugernutzwärmeabgabe wird ein pauschaler Jahresnutzungsgrad von 90% bzw.
    # Verteilverluste von 10% innerhalb der Gebäude angesetzt.
    "Qoutg kwh": "qoutg_kwh",
}

GEMOD_TO_IWU_SIZE_MAPPING: dict[str, str] = {
    "EFH": "SFH",
    "RH": "TH",
    "MFH": "MFH",
    "GMH": "AB",
}

YEAR_RANGE_TO_CLASS_MAPPING: dict[str, str] = {
    "vor1860": "A",
    "1860_1918": "B",
    "1919_1948": "C",
    "1949_1957": "D",
    "1958_1968": "E",
    "1969_1978": "F",
    "1979_1983": "G",
    "1984_1994": "H",
    "1995_2001": "I",
    "2002_2009": "J",
    "2010_nach": "K",
    # "L" (2016 to recent) not reached because the categorization doesn't differentiate that in the official data
}
