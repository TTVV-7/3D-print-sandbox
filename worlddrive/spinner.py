"""World Drive merch: the globe spinner.

    python3 worlddrive/spinner.py

A three-armed fidget spinner round a standard 608 skateboard bearing (22 mm across, 8 mm bore,
7 mm wide): three blue globes on the arms, a yellow road circling through all of them like the
orbit in the World Drive mark, white lane dashes on it and a little white car, all inlaid flush
in the top face in the same four filaments as the keychains and coasters (designs.py). Two
finger caps clip into the bearing's bore from either side.

Printed face up (back down on the bed): the colours change only in the last FACE mm, and
nothing needs a support. PETG; press the bearing in, then the caps.

Writes stl/wd_globe_spinner.{3mf,stl} (the spinner) and stl/wd_spinner_caps.{3mf,stl} (two
caps), and their renders in previews/.
"""
import sys
from pathlib import Path

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import cards          # noqa: E402
import logocard       # noqa: E402
import render         # noqa: E402
from designs import BLUE, NAVY, WHITE, YELLOW, car, export  # noqa: E402

# The bearing, mm: a 608's outside and width; the hole is a press fit in PETG. A bearing that
# drops through wants BEARING_HOLE 0.1 smaller; one that won't go in, 0.1 bigger.
BEARING_OD, BEARING_W, BEARING_BORE = 22.0, 7.0, 8.0
BEARING_HOLE = 22.2
THICK = BEARING_W                     # flush with the bearing on both sides
FACE = logocard.FACE                  # how deep the colours go into the top
GAP = 0.9                             # navy keyline between colours (two 0.4 mm passes)

# The shape, mm from the centre.
HUB_R = 16.0                          # round the bearing: a 5 mm wall
ARM_AT = 27.0                         # each globe's centre
GLOBE_R = 12.5                        # each arm's round end
ROAD_R, ROAD_W = 27.0, 5.2            # the road's circle through the globes, and its width
ROUND = 4.0                           # the inside corners rounded off

# The caps: a disc for a finger, a shoulder that bears on the bearing's inner race only (so the
# cap never rubs the outer one or the body), and a peg into the bore. Two meet in the middle.
CAP_R, CAP_T = 9.5, 1.6
SHOULDER_R, SHOULDER_T = 5.6, 0.6
PEG_R, PEG_LEN = BEARING_BORE / 2 - 0.05, BEARING_W / 2 - 0.15


def globe_art(c, r):
    """A globe at `c`, radius `r`: the disc with its graticule cut out as navy lines, tilted like
    the mark's (designs.mark)."""
    cx, cy = c
    disc = Point(cx, cy).buffer(r, 128)
    lines = [LineString([(cx, cy - r), (cx, cy + r)]), LineString([(cx - r, cy), (cx + r, cy)])]
    ring = affinity.scale(Point(0, 0).buffer(1, 128), r * 0.55, r).exterior
    lines.append(affinity.translate(ring, cx, cy))
    grid = affinity.rotate(unary_union([g.buffer(GAP * 0.5) for g in lines]), -18, origin=(cx, cy))
    return disc.difference(grid)


def arms():
    return [(ARM_AT * np.cos(a), ARM_AT * np.sin(a)) for a in np.radians([90, 210, 330])]


def outline():
    """The spinner's shape: the hub, three round arm ends, and the band the road runs in,
    smoothed into one piece."""
    band = Point(0, 0).buffer(ROAD_R + ROAD_W / 2 + 1.6, 256).difference(
        Point(0, 0).buffer(ROAD_R - ROAD_W / 2 - 1.6, 256))
    spokes = [LineString([(0, 0), c]).buffer(5.5) for c in arms()]
    shape = unary_union([Point(0, 0).buffer(HUB_R, 128), band, *spokes,
                         *[Point(c).buffer(GLOBE_R + 1.2, 128) for c in arms()]])
    return shape.buffer(-ROUND).buffer(ROUND).buffer(ROUND).buffer(-ROUND)


def face_art():
    """{slot: polygons} for the top face: globes blue, the road yellow, its dashes and the car white."""
    globes = unary_union([globe_art(c, GLOBE_R - 0.4) for c in arms()])
    road = Point(0, 0).buffer(ROAD_R + ROAD_W / 2, 256).difference(Point(0, 0).buffer(ROAD_R - ROAD_W / 2, 256))
    road = road.difference(unary_union([Point(c).buffer(GLOBE_R + GAP, 128) for c in arms()]))
    # Dashes round the middle of the road, between the globes.
    dashes = []
    for a in np.radians(np.arange(0, 360, 7.5)):
        p0 = (ROAD_R * np.cos(a), ROAD_R * np.sin(a))
        p1 = (ROAD_R * np.cos(a + 0.055), ROAD_R * np.sin(a + 0.055))
        dashes.append(LineString([p0, p1]).buffer(0.55, cap_style=2))
    # The car on the road between the top globe and the left one, driving round anticlockwise.
    at = np.radians(150)
    shell = car((ROAD_R * np.cos(at), ROAD_R * np.sin(at)), np.degrees(at) + 90, 0.52)
    dashes = unary_union(dashes).intersection(road.buffer(-1.0)).difference(shell.buffer(GAP * 2))
    road = road.difference(unary_union([dashes, shell]).buffer(GAP * 0.6))
    return {"primary": globes, "secondary": road, "pattern": unary_union([dashes, shell])}


def spinner(label="wd_globe_spinner"):
    shape = outline()
    hole = Point(0, 0).buffer(BEARING_HOLE / 2, 128)
    body_2d = shape.difference(hole)
    keep = shape.buffer(-1.2).difference(hole.buffer(1.2))
    body = cards.prisms([body_2d], 0.0, THICK)[0]
    groups, cutters = [], []
    for slot, g in face_art().items():
        polys = logocard.tidy(g.intersection(keep))
        groups.append(dict(slot=slot, element="logo", face="front",
                           mesh=logocard.solid(polys, THICK - FACE - 0.01, FACE + 0.01)))
        cutters.append(logocard.solid(polys, THICK - FACE, FACE + 1.0))
    body = cards.boolean("difference", [body, *cutters])
    groups.insert(0, dict(slot="body", element="body", face="body", mesh=body))
    part = logocard.finish(dict(name="", label=label, card=0, groups=groups, assembled=np.eye(4)))
    x0, y0, x1, y1 = body_2d.bounds
    return part, dict(w=round(x1 - x0, 1), h=round(y1 - y0, 1), t=THICK)


def cap(label):
    """A finger cap, printed disc down: the disc, the shoulder and the peg, a yellow ring on the
    disc's face (which is the bed side, so the ring is its first layers)."""
    disc = cards.prisms([Point(0, 0).buffer(CAP_R, 96)], 0.0, CAP_T)[0]
    shoulder = cards.prisms([Point(0, 0).buffer(SHOULDER_R, 96)], CAP_T - 0.01, SHOULDER_T + 0.01)[0]
    peg = cards.prisms([Point(0, 0).buffer(PEG_R, 96)], CAP_T + SHOULDER_T - 0.01, PEG_LEN + 0.01)[0]
    dot = logocard.tidy(Point(0, 0).buffer(CAP_R - 2.0, 96).difference(Point(0, 0).buffer(CAP_R - 3.4, 96)))
    body = cards.boolean("union", [disc, shoulder, peg])
    body = cards.boolean("difference", [body, logocard.solid(dot, -1.0, FACE + 1.0)])
    groups = [dict(slot="body", element="body", face="body", mesh=body),
              dict(slot="secondary", element="logo", face="front", mesh=logocard.solid(dot, 0.0, FACE))]
    return logocard.finish(dict(name="", label=label, card=0, groups=groups, assembled=np.eye(4)))


# In cards.SLOTS order (body, pattern, primary, secondary).
PALETTE = (NAVY, WHITE, BLUE, YELLOW)


def main():
    out_dir, prev_dir = HERE / "stl", HERE / "previews"
    out_dir.mkdir(exist_ok=True)
    prev_dir.mkdir(exist_ok=True)

    part, info = spinner()
    (out_dir / "wd_globe_spinner.3mf").write_bytes(export([part], PALETTE))
    cards.plate(logocard.weld([part])).export(out_dir / "wd_globe_spinner.stl")
    mesh, cols = render.coloured([part], PALETTE)
    render.render(mesh, prev_dir / "wd_globe_spinner.png", elev=58, azim=-90, zoom=1.3, colours=cols, bg=(236, 238, 242))
    render.render(mesh, prev_dir / "wd_globe_spinner_side.png", elev=22, azim=-70, zoom=1.3, colours=cols, bg=(236, 238, 242))
    print(f"wd_globe_spinner: {info['w']} x {info['h']} x {info['t']} mm, bearing hole {BEARING_HOLE} mm")

    caps = [cap("wd_spinner_cap_a"), cap("wd_spinner_cap_b")]
    (out_dir / "wd_spinner_caps.3mf").write_bytes(export(caps, PALETTE))
    cards.plate(logocard.weld(caps)).export(out_dir / "wd_spinner_caps.stl")
    flip = np.diag([1.0, -1.0, -1.0, 1.0])       # shown disc up, as on the spinner
    mesh, cols = render.coloured(caps[:1], PALETTE, [flip])
    render.render(mesh, prev_dir / "wd_spinner_cap.png", elev=35, azim=-60, zoom=1.0, colours=cols, bg=(236, 238, 242))
    print(f"wd_spinner_caps: 2 x Ø{CAP_R * 2} mm, peg Ø{PEG_R * 2:.2f} x {PEG_LEN:.2f} mm")


if __name__ == "__main__":
    main()
