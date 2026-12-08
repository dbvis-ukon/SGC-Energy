import geopandas as gpd
import matplotlib.patheffects as pe
from matplotlib import pyplot as plt
from shapely import Polygon
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry

from app.processing.data_parsing.boundary.boundary_types import QuarterData
from app.processing.geo_helper import LOCALIZED_CRS, WGS84_CRS
from app.processing.geo_helper.geometry_helper import make_transformer, reproject_geometry

MANUAL_COORDS: list[list[float]] = [
    [9.170168542963983, 47.6588221936379], [9.170077591289555, 47.65870372901845],
    [9.169941706983552, 47.658637226841755], [9.169760390157988, 47.65857387762951],
    [9.169634841427515, 47.65846005310718], [9.169546893560046, 47.65830533229092],
    [9.169507442014558, 47.658029825711616], [9.169487099720792, 47.65775917709319],
    [9.169335258839602, 47.657530394694305], [9.169105301300165, 47.657379874492776],
    [9.168614555004151, 47.657305790682855], [9.168686019769295, 47.6570432710871],
    [9.168820702150478, 47.656721010870065], [9.16903641388382, 47.65648857802912],
    [9.169803590089021, 47.65602642980021], [9.170359393718355, 47.65499907072529],
    [9.170639704979662, 47.65485152339404], [9.172012005173318, 47.65543481224425],
    [9.172436443411868, 47.655480118281446], [9.172809885887125, 47.655402152624134],
    [9.173633441110674, 47.655433836293135], [9.174211106619621, 47.65552343413561],
    [9.175474232389066, 47.65575007419415], [9.175910741600902, 47.65400612518849],
    [9.175990417919502, 47.65399291584382], [9.177137381797108, 47.654537673070855],
    [9.177307152165778, 47.65491784714635], [9.176956226816182, 47.657727626233104],
    [9.176745023031993, 47.65774111102404], [9.176676122181492, 47.657837184191884],
    [9.176470512757728, 47.65785412004678], [9.176420045761368, 47.6578212553523],
    [9.174926895739235, 47.65801915957811], [9.173905531631506, 47.658165123909455],
    [9.172384409807322, 47.65834577153627], [9.171548132842256, 47.658448281958165],
    [9.170983037965959, 47.65851021589808], [9.170634416855128, 47.658598292123735],
    [9.170520347867962, 47.65874271667047]
]


def parse_boundary(polygon: BaseGeometry, polygon_projection: str) -> BaseGeometry:
    transformer = make_transformer(polygon_projection, LOCALIZED_CRS)
    clean_polygon = reproject_geometry(polygon, transformer)

    return clean_polygon


def get_custom_boundary() -> BaseGeometry:
    polygon = Polygon(MANUAL_COORDS)

    return parse_boundary(polygon, WGS84_CRS)


def get_quarter_data(data, debug_flag: bool = False) -> dict[str, QuarterData]:
    quarter_overview_data: dict[str, QuarterData] = {}

    for quarter in data["features"]:
        curr_quarter = quarter["properties"]["STV"]
        raw_polygon = shape(quarter["geometry"])
        # print(raw_polygon)
        proj_polygon = parse_boundary(raw_polygon, WGS84_CRS)
        # print(proj_polygon)

        quarter_overview_data[curr_quarter] = ({
            "id": quarter["properties"]["OBJECTID"],
            "part": quarter["properties"]["STT_HR"],
            "quarter": curr_quarter,
            "geometry": proj_polygon
        })

    if debug_flag:
        quarter_overview_gdf = gpd.GeoDataFrame(
            quarter_overview_data.values(),
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        fig, ax = plt.subplots(figsize=(20, 20))

        quarter_overview_gdf.plot(
            ax=ax,
            color="green",
            edgecolor="black",
            alpha=0.3
        )

        for _, row in quarter_overview_gdf.iterrows():
            pt = row.geometry.representative_point()  # always inside the polygon
            label = "\n".join(c + ": " + str(row[c]) for c in ["id", "part", "quarter"] if row[c] is not None)
            ax.annotate(
                label,
                xy=(pt.x, pt.y),
                fontsize=5,
                ha="center",
                va="center",
                color="black",
                path_effects=[pe.withStroke(linewidth=2, foreground="white")],  # readable halo
            )

        plt.show()

    return quarter_overview_data


def get_boundary_gdf(boundary_polygon: BaseGeometry) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        geometry=[boundary_polygon],
        crs=LOCALIZED_CRS
    )
