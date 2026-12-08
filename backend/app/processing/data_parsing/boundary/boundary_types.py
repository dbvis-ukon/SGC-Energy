from typing import TypedDict, Optional, NotRequired

from shapely.geometry.base import BaseGeometry


class BaseBoundaryType(TypedDict):
    name: str  # quarter id in the DB
    idents: Optional[list[str]]
    title: NotRequired[str]  # display name in the frontend's quarter overview, falls back to name


class QuarterData(TypedDict):
    id: int
    part: str
    quarter: str
    geometry: BaseGeometry


class BoundaryData(BaseBoundaryType):
    geometry: BaseGeometry  # can be Polygon or MultiPolygon
