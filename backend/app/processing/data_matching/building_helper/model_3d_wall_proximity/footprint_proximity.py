import math
from dataclasses import dataclass, field
from typing import TypedDict, cast

from shapely.geometry.base import BaseGeometry
from shapely.strtree import STRtree

from app.processing.data_parsing.building_model.building_model_types import Surface3DGeometryType


class BuildingFootprint(TypedDict):
    building_id: int
    footprint: BaseGeometry
    bbox_2d: tuple[float, float, float, float]  # minx, miny, maxx, maxy
    z_min: float
    z_max: float


@dataclass
class ProximityIndex:
    """
    Two-phase index: call add_building() once per building during your main loop,
    then finalize() once at the end to build the queryable STRtree.
    Querying before finalize() is an error, since the tree doesn't exist yet.
    """
    footprints: list[BuildingFootprint] = field(default_factory=list)
    _tree: STRtree | None = field(default=None, init=False, repr=False)
    _building_id_by_position: dict[int, int] = field(default_factory=dict, init=False, repr=False)

    def add_building(self, building_id: int, geometry: Surface3DGeometryType) -> None:
        if self._tree is not None:
            raise RuntimeError("cannot add buildings after finalize() has been called")
        footprint = extract_ground_footprint(building_id, geometry)
        self.footprints.append(footprint)

    def finalize(self) -> None:
        self._tree = STRtree([fp["footprint"] for fp in self.footprints])
        self._building_id_by_position = {i: fp["building_id"] for i, fp in enumerate(self.footprints)}

    @property
    def tree(self) -> STRtree:
        if self._tree is None:
            raise RuntimeError("index not finalized yet, call finalize() first")
        return self._tree

    def building_id_at(self, position: int) -> int:
        return self._building_id_by_position[position]

    def query_candidates(
            self,
            building_id: int,
            buffer_distance: float = 0.5,
    ) -> list[BuildingFootprint]:
        """
        Returns footprints of buildings whose (buffered) 2D footprint is near
        the given building's footprint. Excludes the building itself.
        Does NOT yet check z-range overlap or wall-level distance - pure 2D candidate generation.
        """
        source = next((fp for fp in self.footprints if fp["building_id"] == building_id), None)
        if source is None:
            raise ValueError(f"unknown building_id: {building_id}")

        buffered = source["footprint"].buffer(buffer_distance)
        positions = self.tree.query(buffered)

        candidates = []
        for pos in positions:
            candidate_id = self.building_id_at(pos)
            if candidate_id == building_id:
                continue
            candidates.append(self.footprints[pos])

        return candidates


def extract_ground_footprint(
        building_id: int,
        geometry: Surface3DGeometryType,
) -> BuildingFootprint:
    """
    Pure extraction from a single Surface3DGeometryType, no new geometric computation:
    - 2D footprint comes from the already-parsed ground geometry.
    - z-range comes from aggregating existing wall surface bboxes
      (walls span full building height; ground/roof may not).
    """
    footprint: BaseGeometry = geometry["geometry"]
    minx, miny, maxx, maxy = footprint.bounds

    z_min = math.inf
    z_max = -math.inf

    wall_surfaces = geometry["surfaces"].get("wall", [])
    if not wall_surfaces:
        print(f"building {building_id}: no wall surfaces, falling back to all surfaces for z-range")
        wall_surfaces = [s for surfaces in geometry["surfaces"].values() for s in surfaces]

    for surface in wall_surfaces:
        bxmin, bymin, bzmin, bxmax, bymax, bzmax = surface["bbox"]
        z_min = min(z_min, bzmin)
        z_max = max(z_max, bzmax)

    if math.isinf(z_min) or math.isinf(z_max):
        print(f"building {building_id}: could not determine z-range, no surfaces found at all")

    return BuildingFootprint(
        building_id=building_id,
        footprint=footprint,
        bbox_2d=(minx, miny, maxx, maxy),
        z_min=z_min,
        z_max=z_max,
    )


####################################################################################################################
# Debug

import matplotlib.pyplot as plt
from shapely import Polygon


def as_polygon(geometry: BaseGeometry, context: str = "") -> Polygon:
    """
    Safely narrow a BaseGeometry to Polygon, raising with useful context if it isn't one.
    Use this at the boundary where generic geometry enters footprint/plotting code.
    """
    if not isinstance(geometry, Polygon):
        raise TypeError(
            f"expected Polygon, got {type(geometry).__name__}"
            + (f" ({context})" if context else "")
        )
    if geometry.is_empty:
        raise ValueError(f"polygon is empty" + (f" ({context})" if context else ""))

    return cast(Polygon, geometry)  # now safe: isinstance already confirmed it


def plot_proximity_check(
        index: ProximityIndex,
        building_id: int,
        buffer_distance: float = 0.5,
) -> None:
    source = next(fp for fp in index.footprints if fp["building_id"] == building_id)
    candidates = index.query_candidates(building_id, buffer_distance)
    candidate_ids = {c["building_id"] for c in candidates}

    fig, ax = plt.subplots(figsize=(10, 10))

    for fp in index.footprints:
        if fp["building_id"] == building_id:
            color, alpha, zorder = "tab:red", 0.6, 3
        elif fp["building_id"] in candidate_ids:
            color, alpha, zorder = "tab:orange", 0.6, 2
        else:
            color, alpha, zorder = "tab:gray", 0.3, 1

        # print(fp["footprint"])
        geom: Polygon = as_polygon(fp["footprint"])
        # print(geom)

        x, y = geom.exterior.xy
        ax.fill(x, y, color=color, alpha=alpha, zorder=zorder, edgecolor="black", linewidth=0.5)

    # draw the buffer boundary around the source building for reference
    buffered = source["footprint"].buffer(buffer_distance)
    bx, by = buffered.exterior.xy
    ax.plot(bx, by, color="tab:red", linestyle="--", linewidth=1, zorder=4)

    # zoom to a reasonable area around the source building, not the whole city
    minx, miny, maxx, maxy = source["footprint"].buffer(buffer_distance * 10).bounds
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_aspect("equal")
    ax.set_title(f"building {building_id}: {len(candidates)} candidate(s) within {buffer_distance}m")

    plt.show()
