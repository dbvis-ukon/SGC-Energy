import mapbox_earcut as earcut
import numpy as np

from app.processing.data_parsing.building_model.building_model_types import Coord3D, PlanarSurface, TriMesh
from app.processing.data_parsing.building_model.model_geometry_helper import _normalize, _cross, _dot


def earcut_function(vertices_2d_flat: list[float], ring_lengths: list[int]) -> list[int]:
    """
    ring_lengths = [len(outer), len(outer)+len(hole1), ...]
    """
    if len(vertices_2d_flat) % 2 != 0:
        raise ValueError("vertex buffer length must be divisible by 2")

    verts_arr = np.asarray(vertices_2d_flat, dtype=np.float32).reshape((-1, 2))

    if not ring_lengths:
        raise ValueError("ring_lengths must contain at least the outer ring end")

    ring_ends = np.asarray(ring_lengths, dtype=np.uint32)

    tri = earcut.triangulate_float32(verts_arr, ring_ends)
    return tri.tolist()


def plane_basis_from_normal(n: Coord3D) -> tuple[Coord3D, Coord3D]:
    n = _normalize(n)
    # right hand rule
    helper = (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (0.0, 1.0, 0.0)
    u = _normalize(_cross(helper, n))
    v = _normalize(_cross(n, u))
    return u, v


def project_to_2d(p: Coord3D, u: Coord3D, v: Coord3D) -> tuple[float, float]:
    return _dot(p, u), _dot(p, v)


def triangulate_planar_surface(
        surface: PlanarSurface,
        anchor: Coord3D,
) -> tuple[list[float], list[int], list[float]]:
    """
    Returns (positions, indices, normals)
    """
    u, v = plane_basis_from_normal(surface["normal"])

    def strip_close(r: list[Coord3D]) -> list[Coord3D]:
        return r[:-1] if len(r) > 1 and r[0] == r[-1] else r

    outer = strip_close(surface["outer"])
    holes = [strip_close(h) for h in surface["holes"]]

    vertices_3d = []
    vertices_2d = []
    ring_ends = []

    # outer
    for p in outer:
        vertices_3d.append(p)
        x, y = project_to_2d(p, u, v)
        vertices_2d.extend([x, y])

    ring_ends.append(len(outer))

    # holes
    cursor = len(outer)
    for h in holes:
        for p in h:
            vertices_3d.append(p)
            x, y = project_to_2d(p, u, v)
            vertices_2d.extend([x, y])
        cursor += len(h)
        ring_ends.append(cursor)

    # triangulate given 2D polygons with potentially holes
    tri_indices = earcut_function(vertices_2d, ring_ends)
    # print(tri_indices)

    # build buffers (LOCAL coords)
    positions: list[float] = []
    normals: list[float] = []
    n = surface["normal"]

    for p in vertices_3d:
        positions.extend([p[0], p[1], p[2]])
        normals.extend([n[0], n[1], n[2]])

    return positions, list(map(int, tri_indices)), normals


def build_combined_mesh(
        surfaces: list[PlanarSurface],
        anchor: Coord3D,
) -> TriMesh:
    positions: list[float] = []
    indices: list[int] = []
    normals: list[float] = []

    vertex_offset = 0

    for s in surfaces:
        p, idx, nrm = triangulate_planar_surface(s, anchor)

        positions.extend(p)
        normals.extend(nrm)
        indices.extend(i + vertex_offset for i in idx)
        vertex_offset += len(p) // 3

    return TriMesh(
        positions=positions,
        indices=indices,
        normals=normals,
    )
