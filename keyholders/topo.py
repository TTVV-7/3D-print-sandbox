"""Topographic contour lines of a made-up hill, as 2D shapely geometry."""
import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from skimage.measure import find_contours

LINE_W = 0.9                # contour line width, ~2 extrusions of a 0.4 nozzle
CONTOUR_STEP = 3.6          # rough spacing of the contour lines


def as_polys(g):
    if g.is_empty:
        return []
    return [p for p in getattr(g, "geoms", [g]) if isinstance(p, Polygon) and p.area > 0.6]


def terrain(bounds, seed, step=CONTOUR_STEP):
    """Contour lines of a made-up hill over `bounds`, as buffered shapely lines."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = bounds
    res = 0.4
    gx, gy = np.meshgrid(np.arange(x0 - 5, x1 + 5, res), np.arange(y0 - 5, y1 + 5, res))
    h = np.zeros_like(gx)
    span = max(x1 - x0, y1 - y0)
    n = max(6, int((x1 - x0)*(y1 - y0) / 450))      # hills and hollows, more on a bigger face
    for _ in range(n):
        cx, cy = rng.uniform(x0 - 5, x1 + 5), rng.uniform(y0 - 5, y1 + 5)
        s = rng.uniform(0.07, 0.18)*span
        h += rng.choice([-1, 1]) * rng.uniform(0.5, 1.0) * np.exp(-((gx - cx)**2 + (gy - cy)**2) / (2*s*s))
    for _ in range(3):                              # a little ripple so it reads as ground, not a lens
        k = rng.uniform(0.05, 0.14); a = rng.uniform(0, np.pi)
        h += 0.06*np.sin(k*(np.cos(a)*gx + np.sin(a)*gy) + rng.uniform(0, 6))

    # levels spaced so the lines come out ~`step` apart where the slope is average
    g = np.hypot(*np.gradient(h, res))
    dl = np.mean(g) * step
    lines = []
    for lv in np.arange(h.min() + dl/2, h.max(), dl):
        for c in find_contours(h, lv):
            if len(c) > 6:
                pts = np.c_[x0 - 5 + c[:, 1]*res, y0 - 5 + c[:, 0]*res]
                lines.append(LineString(pts).simplify(0.08))
    ink = unary_union([ln.buffer(LINE_W/2, quad_segs=4) for ln in lines])
    # where lines crowd together they fuse into a solid patch: drop those
    return unary_union([p for p in as_polys(ink) if p.buffer(-LINE_W*0.75).is_empty or p.area < 4])


