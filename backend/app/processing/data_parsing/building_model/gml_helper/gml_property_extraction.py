from lxml import etree
from lxml.etree import _Element

from app.processing.data_parsing.building_model.gml_helper.gml_types import GML_ID, CURR_NAMESPACES


def build_id_lookup(root: _Element) -> dict[str, _Element]:
    """gml:id -> element. Build once per file; used to resolve xlink:href."""
    return {
        el.get(GML_ID): el
        for el in root.iter(tag=etree.Element)
        if el.get(GML_ID) is not None
    }


def extract_alkis_id(building_el: _Element) -> str:
    return building_el.get(GML_ID) or "unknown"


def extract_creation_date(building_el: _Element) -> str | None:
    return (
        el.text.strip()  # used for resolving the actual value if it exists
        if (el := building_el.find("core:creationDate", namespaces=CURR_NAMESPACES)) is not None
        else None
    )


# roofType code per Building / BuildingPart gml:id, parts fall back to the building's code
def extract_roof_types(building_el: _Element) -> dict[str, str | None]:
    def own_code(unit_el: _Element) -> str | None:
        el = unit_el.find("bldg:roofType", namespaces=CURR_NAMESPACES)
        return el.text.strip() if el is not None and el.text else None

    building_code = own_code(building_el)
    units = [building_el, *building_el.iterfind(".//bldg:BuildingPart", namespaces=CURR_NAMESPACES)]
    return {unit.get(GML_ID, "unknown"): own_code(unit) or building_code for unit in units}


def extract_address(building_el: _Element) -> str:
    # default values for buildings with no direct address
    addr: dict[str, str | int] = {"address_street": "", "address_number": -1}

    address_el = building_el.find("bldg:address", namespaces=CURR_NAMESPACES)
    if address_el is None:
        return str(addr["address_number"])

    # Country
    country = address_el.find(
        ".//xal:CountryName", namespaces=CURR_NAMESPACES
    )
    if country is not None and country.text:
        addr["country"] = country.text.strip()

    # City / locality
    city = address_el.find(
        ".//xal:LocalityName", namespaces=CURR_NAMESPACES
    )
    if city is not None and city.text:
        addr["city"] = city.text.strip()

    # Street name
    street = address_el.find(
        ".//xal:ThoroughfareName", namespaces=CURR_NAMESPACES
    )
    if street is not None and street.text:
        addr["address_street"] = street.text.strip()

    # house_address_regex = re.compile(r"^\s*(\d+)\s*(.*)\s*$")

    number_el = address_el.find(
        ".//xal:ThoroughfareNumber", namespaces=CURR_NAMESPACES
    )

    if number_el is not None and number_el.text:
        raw = number_el.text.strip()
        addr["address_number"] = raw

        # m = house_address_regex.match(raw)
        # addr["address_number"] = int(m.group(1)) if m else -1
        # addr["address_addendum"] = m.group(2) or "" if m else ""

    return addr["address_street"] + ", " + str(addr["address_number"])
