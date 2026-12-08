import mapbox_earcut as earcut
import numpy as np

from app.processing.data_parsing.building_model.building_model_types import Coord3D, PlanarSurface, TriMesh
from app.processing.data_parsing.building_model.geometry_helper.model_geometry_helper import _normalize, _cross

RING_EPS = 1e-6  # m, points closer than this are treated as identical
AREA_CHECK_REL_TOL = 0.01  # report if triangulated area deviates by more than 1%


def plane_basis_from_normal(n: Coord3D) -> tuple[Coord3D, Coord3D]:
    """Orthonormal (u, v) in the plane, with (u, v, n) right-handed: CCW in (u,v) == facing along n."""
    n = _normalize(n)
    helper = (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (0.0, 1.0, 0.0)
    u = _normalize(_cross(helper, n))
    v = _normalize(_cross(n, u))
    return u, v


def _same_point(a: Coord3D, b: Coord3D) -> bool:
    return abs(a[0] - b[0]) <= RING_EPS and abs(a[1] - b[1]) <= RING_EPS and abs(a[2] - b[2]) <= RING_EPS


def clean_ring(ring: list[Coord3D]) -> list[Coord3D]:
    """Drop consecutive duplicates and the closing point (earcut wants open rings)."""
    out: list[Coord3D] = []
    for p in ring:
        if not out or not _same_point(p, out[-1]):
            out.append(p)
    if len(out) > 1 and _same_point(out[0], out[-1]):
        out.pop()
    return out


def triangulate_planar_surface(surface: PlanarSurface) -> tuple[np.ndarray, np.ndarray] | None:
    """
    Returns (vertices (N,3) float64, triangles (M,3) uint32) in local coords,
    with every triangle wound so its front face points along surface["normal"].
    """
    outer = clean_ring(surface["outer"])
    if len(outer) < 3:
        return None
    holes = [h for h in (clean_ring(h) for h in surface["holes"]) if len(h) >= 3]
    rings = [outer] + holes

    verts_3d = np.array([p for r in rings for p in r], dtype=np.float64)
    ring_ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)

    u, v = plane_basis_from_normal(surface["normal"])
    verts_2d = np.column_stack((verts_3d @ np.array(u), verts_3d @ np.array(v)))

    tris = np.asarray(earcut.triangulate_float64(verts_2d, ring_ends), dtype=np.uint32).reshape(-1, 3)
    if tris.size == 0:
        return None

    # enforce CCW in (u, v) => front face along the normal
    a, b, c = verts_2d[tris[:, 0]], verts_2d[tris[:, 1]], verts_2d[tris[:, 2]]
    signed = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    cw = signed < 0
    tris[cw] = tris[cw][:, [0, 2, 1]]

    return verts_3d, tris


def triangulated_area(verts: np.ndarray, tris: np.ndarray) -> float:
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2)


def build_combined_mesh(surfaces: list[PlanarSurface]) -> TriMesh:
    all_pos, all_idx, all_nrm = [], [], []
    offset = 0

    for s in surfaces:
        result = triangulate_planar_surface(s)
        if result is None:
            print(f"!! triangulation failed for surface {s['surface_id']} ({s['kind']})")
            continue
        verts, tris = result

        tri_area = triangulated_area(verts, tris)
        if s["area"] > 0 and abs(tri_area - s["area"]) / s["area"] > AREA_CHECK_REL_TOL:
            print(f"!! surface {s['surface_id']}: triangulated area {tri_area:.2f} m² "
                  f"vs polygon area {s['area']:.2f} m² (self-intersecting ring?)")

        all_pos.append(verts)
        all_idx.append(tris + offset)
        all_nrm.append(np.tile(s["normal"], (len(verts), 1)))
        offset += len(verts)

    if not all_pos:
        return TriMesh(positions=[], indices=[], normals=[])

    return TriMesh(
        positions=np.concatenate(all_pos).ravel().tolist(),
        indices=np.concatenate(all_idx).ravel().astype(int).tolist(),
        normals=np.concatenate(all_nrm).ravel().tolist(),
    )
