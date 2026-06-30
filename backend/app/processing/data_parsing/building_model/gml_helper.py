from collections import defaultdict

from lxml import etree
from lxml.etree import _Element

CURR_NAMESPACES = {
    "core": "http://www.opengis.net/citygml/1.0",
    "bldg": "http://www.opengis.net/citygml/building/1.0",
    "gml": "http://www.opengis.net/gml",
    "gen": "http://www.opengis.net/citygml/generics/1.0",
    "xlink": "http://www.w3.org/1999/xlink",
    "xal": "urn:oasis:names:tc:ciq:xsdschema:xAL:2.0",
}


def qname(el: _Element):
    q = etree.QName(el)
    return q.namespace, q.localname


def make_tree() -> dict:
    return defaultdict(make_tree)


def build_structure_tree(root_el: _Element) -> dict:
    tree: dict = make_tree()

    def walk(el: _Element, node: dict):
        for child in el:
            ns, name = qname(child)
            walk(child, node[name])

    walk(root_el, tree)
    return tree


def merge_trees(target: dict, source: dict):
    """
    Merge `source` tree into `target` tree in-place.
    Existing branches are preserved; new ones are added.
    """
    for key, source_subtree in source.items():
        target_subtree = target[key]  # auto-creates if missing
        merge_trees(target_subtree, source_subtree)


def print_tree(tree: dict, indent: int = 0):
    for k, v in tree.items():
        print("  " * indent + f"- {k}")
        print_tree(v, indent + 1)


def extract_address(building_el: _Element) -> str:
    # default values for buildings with no direct address
    addr: dict[str, str | int] = {"address_street": "", "address_number": -1}

    address_el = building_el.find("bldg:address", namespaces=CURR_NAMESPACES)
    if address_el is None:
        return addr["address_number"]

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
