from app.processing.data_parsing.building_model.building_model_types import RawGMLSurfaceType

CURR_NAMESPACES = {
    "core": "http://www.opengis.net/citygml/1.0",
    "bldg": "http://www.opengis.net/citygml/building/1.0",
    "gml": "http://www.opengis.net/gml",
    "gen": "http://www.opengis.net/citygml/generics/1.0",
    "xlink": "http://www.w3.org/1999/xlink",
    "xal": "urn:oasis:names:tc:ciq:xsdschema:xAL:2.0",
}

_BLDG, _GML, _XLINK = CURR_NAMESPACES["bldg"], CURR_NAMESPACES["gml"], CURR_NAMESPACES["xlink"]

GML_ID = f"{{{_GML}}}id"
XLINK_HREF = f"{{{_XLINK}}}href"
POLYGON_TAG = f"{{{_GML}}}Polygon"
UNIT_TAGS = {f"{{{_BLDG}}}Building", f"{{{_BLDG}}}BuildingPart"}

HULL_TYPES: set[RawGMLSurfaceType] = {"GroundSurface", "RoofSurface", "WallSurface", "ClosureSurface"}
