"""World Drive merch: the orbit spinner.

    python3 worlddrive/orbit_spinner.py

A three-armed fidget spinner on four 608 skateboard bearings: one in the middle, one in each arm.
The worlds are caps pressed into the arms' bearings, so each one spins on its own while the whole
spinner spins: the Earth, the Moon and an asteroid, round a Sun in the middle, with the yellow
road between them as their orbit (a car on it, as in the World Drive mark). The bearings in the
arms are its weights too, so it spins far longer than the one-bearing globe spinner (spinner.py).

Four filaments, as the keychains and coasters (designs.py): navy (the body, space, the craters
and keylines), blue (the Earth), yellow (the road, the Sun and the asteroid, as if sunlit) and
white (the Moon, the lane dashes, the car). The body prints face up; the caps print face down,
their pictures in their first layers. No supports.

Writes stl/wd_orbit_spinner.{3mf,stl} (the body), stl/wd_orbit_caps.{3mf,stl} (the Sun, the
three worlds and four plain caps for the back), and renders in previews/: the body and the
spinner put together.
"""
import sys
from pathlib import Path

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import cards          # noqa: E402
import logocard       # noqa: E402
import render         # noqa: E402
from designs import car, export  # noqa: E402
from spinner import (BEARING_HOLE, FACE, GAP, PALETTE, PEG_LEN, PEG_R, ROUND, SHOULDER_R,  # noqa: E402
                     THICK, globe_art)

# The shape, mm from the centre: four bearing holes, a 3 mm wall round each.
WALL = 3.0
LOBE_R = BEARING_HOLE / 2 + WALL      # round each bearing, the middle one included
ARM_AT = 29.5                         # each arm's bearing; the middle's and an arm's walls 1.3 mm apart
ROAD_W = 5.2                          # the road's width, on the circle through the arms' bearings

# The caps: a world is a disc on the arm, a little bigger than the bearing so it hides it; the
# shoulder bears on the inner race only and holds the disc 0.8 mm off the body so it never rubs.
WORLD_R, SUN_R, BACK_R = 12.5, 10.0, 9.5
CAP_T = 2.0
SHOULDER_T = 0.8


def arms():
    return [(ARM_AT * np.cos(a), ARM_AT * np.sin(a)) for a in np.radians([90, 210, 330])]


def outline():
    band = Point(0, 0).buffer(ARM_AT + ROAD_W / 2 + 1.6, 256).difference(
        Point(0, 0).buffer(ARM_AT - ROAD_W / 2 - 1.6, 256))
    spokes = [LineString([(0, 0), c]).buffer(6.0) for c in arms()]
    shape = unary_union([Point(0, 0).buffer(LOBE_R, 128), band, *spokes,
                         *[Point(c).buffer(LOBE_R, 128) for c in arms()]])
    return shape.buffer(-ROUND).buffer(ROUND).buffer(ROUND).buffer(-ROUND)


def holes():
    return unary_union([Point(c).buffer(BEARING_HOLE / 2, 128) for c in [(0, 0), *arms()]])


def body_art():
    """The road between the worlds, its dashes and the car, on the body's top face."""
    road = Point(0, 0).buffer(ARM_AT + ROAD_W / 2, 256).difference(Point(0, 0).buffer(ARM_AT - ROAD_W / 2, 256))
    road = road.difference(unary_union([Point(c).buffer(LOBE_R + GAP, 128) for c in arms()]))
    dashes = []
    for a in np.radians(np.arange(0, 360, 7.0)):
        p0 = (ARM_AT * np.cos(a), ARM_AT * np.sin(a))
        p1 = (ARM_AT * np.cos(a + 0.05), ARM_AT * np.sin(a + 0.05))
        dashes.append(LineString([p0, p1]).buffer(0.55, cap_style=2))
    at = np.radians(150)
    shell = car((ARM_AT * np.cos(at), ARM_AT * np.sin(at)), np.degrees(at) + 90, 0.52)
    dashes = unary_union(dashes).intersection(road.buffer(-1.0)).difference(shell.buffer(GAP * 2))
    road = road.difference(unary_union([dashes, shell]).buffer(GAP * 0.6))
    return {"secondary": road, "pattern": unary_union([dashes, shell])}


def body(label="wd_orbit_spinner"):
    shape = outline()
    body_2d = shape.difference(holes())
    keep = shape.buffer(-1.2).difference(holes().buffer(1.2))
    solid = cards.prisms([body_2d], 0.0, THICK)[0]
    groups, cutters = [], []
    for slot, g in body_art().items():
        polys = logocard.tidy(g.intersection(keep))
        groups.append(dict(slot=slot, element="logo", face="front",
                           mesh=logocard.solid(polys, THICK - FACE - 0.01, FACE + 0.01)))
        cutters.append(logocard.solid(polys, THICK - FACE, FACE + 1.0))
    solid = cards.boolean("difference", [solid, *cutters])
    groups.insert(0, dict(slot="body", element="body", face="body", mesh=solid))
    part = logocard.finish(dict(name="", label=label, card=0, groups=groups, assembled=np.eye(4)))
    x0, y0, x1, y1 = body_2d.bounds
    return part, dict(w=round(x1 - x0, 1), h=round(y1 - y0, 1))


# ----------------------------------------------------------- the worlds ---

def craters(spots):
    return unary_union([Point(x, y).buffer(r, 48) for x, y, r in spots])


def earth():
    return {"primary": globe_art((0, 0), WORLD_R - 1.2)}


def moon():
    """White, with navy craters of a few sizes, one with a ray of white left in its middle."""
    r = WORLD_R - 1.2
    disc = Point(0, 0).buffer(r, 128)
    holes_ = craters([(-4.2, 3.4, 2.6), (3.8, 5.2, 1.7), (4.6, -3.2, 3.1), (-3.2, -5.4, 1.9),
                      (0.6, 0.2, 1.2), (-7.6, -1.0, 1.4), (7.9, 1.8, 1.1)])
    peaks = Point(4.6, -3.2).buffer(0.9, 24)             # a central peak in the big one
    return {"pattern": disc.difference(holes_).union(peaks)}


def asteroid():
    """A lumpy yellow rock, as if lit by the Sun, its craters navy, on a navy disc of space."""
    t = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    rad = 9.6 * (1 + 0.10 * np.sin(2 * t + 0.6) + 0.06 * np.sin(3 * t + 1.9) + 0.035 * np.sin(5 * t + 0.4))
    rock = affinity.rotate(Polygon(np.column_stack([rad * np.cos(t), rad * np.sin(t)])), 20, origin=(0, 0))
    pits = craters([(-3.0, 2.2, 1.8), (2.8, -2.6, 2.3), (3.6, 3.4, 1.1), (-4.2, -3.6, 1.0), (0.2, -0.2, 0.9)])
    return {"secondary": rock.buffer(0).difference(pits)}


def sun():
    """A yellow disc and eight rays, navy between them."""
    core = Point(0, 0).buffer(5.6, 96)
    rays = []
    for a in np.radians(np.arange(0, 360, 45) + 22.5):
        tip = (9.0 * np.cos(a), 9.0 * np.sin(a))
        side = np.array([-np.sin(a), np.cos(a)]) * 1.5
        base = np.array([6.6 * np.cos(a), 6.6 * np.sin(a)])
        rays.append(Polygon([tuple(base + side), tip, tuple(base - side)]))
    return {"secondary": unary_union([core, *rays])}


def cap(art, radius, label):
    """A cap printed face down: the disc (its picture in the first FACE mm), the shoulder and the
    peg up into the bearing. `art` is {slot: geometry} or None for a plain navy back cap."""
    shoulder = cards.prisms([Point(0, 0).buffer(SHOULDER_R, 96)], CAP_T - 0.01, SHOULDER_T + 0.01)[0]
    peg = cards.prisms([Point(0, 0).buffer(PEG_R, 96)], CAP_T + SHOULDER_T - 0.01, PEG_LEN + 0.01)[0]
    disc_2d = Point(0, 0).buffer(radius, 128)
    solid = cards.boolean("union", [cards.prisms([disc_2d], 0.0, CAP_T)[0], shoulder, peg])
    groups = []
    keep = disc_2d.buffer(-0.8)
    for slot, g in (art or {}).items():
        polys = logocard.tidy(g.intersection(keep))
        groups.append(dict(slot=slot, element="logo", face="front", mesh=logocard.solid(polys, 0.0, FACE)))
        solid = cards.boolean("difference", [solid, logocard.solid(polys, -1.0, FACE + 1.0)])
    groups.insert(0, dict(slot="body", element="body", face="body", mesh=solid))
    return logocard.finish(dict(name="", label=label, card=0, groups=groups, assembled=np.eye(4)))


def caps():
    tops = [cap(sun(), SUN_R, "wd_orbit_cap_sun"), cap(earth(), WORLD_R, "wd_orbit_cap_earth"),
            cap(moon(), WORLD_R, "wd_orbit_cap_moon"), cap(asteroid(), WORLD_R, "wd_orbit_cap_asteroid")]
    backs = [cap(None, BACK_R, f"wd_orbit_cap_back_{i + 1}") for i in range(4)]
    return tops, backs


def assembled(body_part, tops, backs):
    """The parts and a transform each, as the spinner goes together: a top cap turned face up on
    each bearing, a back cap under it."""
    up = np.eye(4)
    up[1, 1] = up[2, 2] = -1.0                       # face up: turned over about x
    spots = [(0.0, 0.0), *arms()]
    parts, moves = [body_part], [np.eye(4)]
    for (x, y), top, back in zip(spots, tops, backs):
        m = up.copy()
        m[:3, 3] = (x, y, THICK + SHOULDER_T + CAP_T)
        parts.append(top)
        moves.append(m)
        b = np.eye(4)
        b[:3, 3] = (x, y, -(SHOULDER_T + CAP_T))
        parts.append(back)
        moves.append(b)
    return parts, moves


def main():
    out_dir, prev_dir = HERE / "stl", HERE / "previews"
    out_dir.mkdir(exist_ok=True)
    prev_dir.mkdir(exist_ok=True)
    bg = (236, 238, 242)

    part, info = body()
    (out_dir / "wd_orbit_spinner.3mf").write_bytes(export([part], PALETTE))
    cards.plate(logocard.weld([part])).export(out_dir / "wd_orbit_spinner.stl")
    mesh, cols = render.coloured([part], PALETTE)
    render.render(mesh, prev_dir / "wd_orbit_spinner_body.png", elev=58, azim=-90, zoom=1.3, colours=cols, bg=bg)
    print(f"wd_orbit_spinner: {info['w']} x {info['h']} x {THICK} mm, 4 bearing holes {BEARING_HOLE} mm")

    tops, backs = caps()
    (out_dir / "wd_orbit_caps.3mf").write_bytes(export(tops + backs, PALETTE, row_w=True))
    cards.plate(logocard.weld(tops + backs)).export(out_dir / "wd_orbit_caps.stl")
    print(f"wd_orbit_caps: Sun Ø{SUN_R * 2}, worlds Ø{WORLD_R * 2}, 4 back caps Ø{BACK_R * 2} mm")

    parts, moves = assembled(part, tops, backs)
    mesh, cols = render.coloured(parts, PALETTE, moves)
    render.render(mesh, prev_dir / "wd_orbit_spinner.png", elev=58, azim=-90, zoom=1.3, colours=cols, bg=bg)
    render.render(mesh, prev_dir / "wd_orbit_spinner_side.png", elev=20, azim=-70, zoom=1.3, colours=cols, bg=bg)


if __name__ == "__main__":
    main()
