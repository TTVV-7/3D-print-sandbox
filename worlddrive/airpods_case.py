"""World Drive merch: AirPods cases.

    python3 worlddrive/airpods_case.py            # every model
    python3 worlddrive/airpods_case.py pro2       # one

A two-piece case in TPU, one colour, so there's no colour change in TPU and none of its
stringing: a lid shell and a body shell, split at the lid's seam so the lid still opens, with
openings for the port, the status light and (on the Pro models) the lanyard loop. The colour comes
from a badge: a small World Drive globe printed in the four PETG colours the keychains use, set
in a shallow pocket on the front of the body (pressed in, a dot of glue if it's loose).

The case's shape is Apple's published size (MODELS) as two rounded profiles crossed: the front
view, a rounded rectangle, and the top view, a rounded rectangle almost as round as it is deep.
Apple doesn't publish where the lid's seam, the light or the lanyard loop are, so those are
estimates, marked in MODELS: measure your own case and change them after a test print.

Writes, for each model, stl/wd_airpods_<model>_case.{3mf,stl} (the lid and the body, one
plate), and stl/wd_airpods_badge.{3mf,stl} (the badge, the same for every model), and renders
in previews/.
"""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import cards          # noqa: E402
import logocard       # noqa: E402
import render         # noqa: E402
import trimesh        # noqa: E402
from designs import BLUE, NAVY, WHITE, YELLOW, export  # noqa: E402
from spinner import GAP, globe_art  # noqa: E402

# Each case: Apple's height, width and depth (mm; support.apple.com tech specs), how round its
# corners are seen from the front and from the top, and the estimates: the seam (mm down from
# the top), the status light (mm down from the seam; None for none on the front) and the
# lanyard loop on the right side (its middle, mm up from the bottom; None for none).
MODELS = {
    "pro2": dict(name="AirPods Pro 2", h=45.2, w=60.6, d=21.7, front_r=10.0, top_r=9.6,
                 seam=13.0, light=6.0, lanyard=7.5),
    "pro3": dict(name="AirPods Pro 3", h=47.2, w=62.2, d=21.8, front_r=10.5, top_r=9.6,
                 seam=13.5, light=6.0, lanyard=7.5),
    "airpods4": dict(name="AirPods 4", h=46.2, w=50.1, d=21.2, front_r=11.0, top_r=9.4,
                     seam=14.5, light=None, lanyard=None),
    "airpods3": dict(name="AirPods 3", h=46.4, w=54.4, d=21.38, front_r=11.0, top_r=9.5,
                     seam=14.0, light=None, lanyard=None),
}

WALL = 1.4            # TPU, mm: enough to take a drop, thin enough to keep the lid's click
FIT = 0.0             # TPU stretches: snug to Apple's size. 0.2 for a looser, stiffer TPU
SEAM_GAP = 0.8        # between the lid shell and the body shell
HINGE_W, HINGE_DROP = 22.0, 2.5   # the body's back wall cut down at the hinge, so the lid opens
PORT = (13.0, 7.0)    # the opening under the port (USB-C or Lightning), wide x deep
LANYARD = (7.0, 6.0)  # the loop's slot, tall x deep
LIGHT_D = 4.0
BADGE_D, BADGE_T, POCKET = 18.0, 1.0, 0.8    # the badge's size and thickness; the pocket's depth


def rounded(x0, y0, x1, y1, r):
    r = min(r, (x1 - x0) / 2 - 1e-3, (y1 - y0) / 2 - 1e-3)
    return box(x0, y0, x1, y1).buffer(-r, quad_segs=24).buffer(r, quad_segs=24)


def along_y(poly, depth):
    """A shape drawn as (x, z) made solid along y, from -depth/2 to depth/2."""
    polys = [g for g in getattr(poly, "geoms", [poly]) if g.geom_type == "Polygon" and not g.is_empty]
    meshes = cards.prisms(polys, -depth / 2, depth)
    m = meshes[0] if len(meshes) == 1 else trimesh.util.concatenate(meshes)
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0)))
    return m


def pebble(m, grow):
    """The case's shape grown by `grow` all round: its front view (x, z) crossed with its top
    view (x, y). z is up from the bottom of the case, x across, y front (-) to back (+)."""
    w, h, d = m["w"] + 2 * grow, m["h"] + 2 * grow, m["d"] + 2 * grow
    front = rounded(-w / 2, -grow, w / 2, m["h"] + grow, m["front_r"] + grow)
    top = rounded(-w / 2, -d / 2, w / 2, d / 2, m["top_r"] + grow)
    return cards.boolean("intersection", [along_y(front, d + 2), cards.prisms([top], -grow - 1, h + 2)[0]])


def slab(x0, x1, y0, y1, z0, z1):
    return cards.prisms([box(x0, y0, x1, y1)], z0, z1 - z0)[0]


def shells(m, design="plain"):
    """The lid shell and the body shell, as they sit on the case, with `design`'s raised ribs
    (DESIGNS) on the outside."""
    inner, outer = pebble(m, FIT), pebble(m, FIT + WALL)
    shell = cards.boolean("difference", [outer, inner])
    big = m["w"] + 10
    split = m["h"] - m["seam"]
    pattern = DESIGNS[design]["pattern"](m) if DESIGNS[design]["pattern"] else None
    if pattern is not None:
        # The ribs: the pattern where it meets a skin RIB thick on the outside, off the floor (so
        # the case stands flat), clear of the seam (so the lid still closes), the light and the
        # badge.
        skin = cards.boolean("difference", [pebble(m, FIT + WALL + RIB), pebble(m, FIT + WALL - 0.2)])
        keep_off = [slab(-big, big, -big, big, -10, 2.0),
                    slab(-big, big, -big, big, split - SEAM_GAP / 2 - 0.6, split + SEAM_GAP / 2 + 0.6)]
        if DESIGNS[design]["badge"]:
            clear = along_y(Point(0, pocket_z(m)).buffer(BADGE_D / 2 + 1.2, 96), 8)
            keep_off.append(clear.apply_translation((0, -m["d"] / 2 - 4, 0)))
        if m["light"] is not None:
            clear = along_y(Point(0, split - m["light"]).buffer(LIGHT_D / 2 + 1.0, 48), 8)
            keep_off.append(clear.apply_translation((0, -m["d"] / 2 - 4, 0)))
        ribs = cards.boolean("intersection", [skin, pattern])
        ribs = cards.boolean("difference", [ribs, *keep_off])
        cut = DESIGNS[design].get("grooves")
        if cut:
            ribs = cards.boolean("difference", [ribs, cut(m)])
        shell = cards.boolean("union", [shell, ribs])
    lid = cards.boolean("intersection", [shell, slab(-big, big, -big, big, split + SEAM_GAP / 2, m["h"] + 10)])
    body = cards.boolean("intersection", [shell, slab(-big, big, -big, big, -10, split - SEAM_GAP / 2)])
    cuts = [
        # under the port, through the floor
        slab(-PORT[0] / 2, PORT[0] / 2, -PORT[1] / 2, PORT[1] / 2, -5, 1.0),
        # the hinge: the back wall cut down, so the lid's shell clears it as it opens
        slab(-HINGE_W / 2, HINGE_W / 2, 0, big, split - SEAM_GAP / 2 - HINGE_DROP, split),
    ]
    if m["light"] is not None:
        z = split - m["light"]
        light = Point(0, z).buffer(LIGHT_D / 2, 32)
        cuts.append(along_y(light, 4).apply_translation((0, -m["d"] / 2, 0)))
    if m["lanyard"] is not None:
        z, (tall, deep) = m["lanyard"], LANYARD
        cuts.append(slab(m["w"] / 2 - 4, m["w"] / 2 + 5, -deep / 2, deep / 2, z - tall / 2, z + tall / 2))
    # The badge's pocket, in the middle of the body's front, under the light.
    if DESIGNS[design]["badge"]:
        pz = pocket_z(m)
        pocket = along_y(Point(0, pz).buffer(BADGE_D / 2 + 0.15, 96), 2 * POCKET)
        cuts.append(pocket.apply_translation((0, -m["d"] / 2 - FIT - WALL, 0)))
    body = cards.boolean("difference", [body, *cuts])
    return lid, body


# ------------------------------------------------------------ the designs ---

RIB, RIB_W = 0.6, 1.2       # how far the ribs stand off the case, and how wide (three TPU lines)


def walls(m):
    return m["w"] + 20, m["d"] + 20, m["h"] + 20


def grid(m):
    """The globe grid: parallels round the case, and meridians up its sides and across the lid,
    meeting in the middle of the top like lines of longitude at a pole."""
    L, D, H = walls(m)
    split = m["h"] - m["seam"]
    out = []
    for k in (0.24, 0.5):                       # parallels on the body (the lid has its meridians)
        z = split * k * 2 if k == 0.5 else split * 0.3
        out.append(slab(-L, L, -D, D, z - RIB_W / 2, z + RIB_W / 2))
    for a in np.radians(np.arange(0, 180, 30)):
        s = cards.prisms([box(-L, -RIB_W / 2, L, RIB_W / 2)], -10, H)[0]
        s.apply_transform(trimesh.transformations.rotation_matrix(a, (0, 0, 1)))
        out.append(s)
    return trimesh.util.concatenate(out)


def topo(m):
    """Topo map: contour lines of two hills, over the front and the back."""
    w, h = m["w"], m["h"]
    hills = [((-0.18 * w, 0.62 * h), 0.42 * w, 0.7), ((0.26 * w, 0.28 * h), 0.36 * w, 2.1)]
    step, rings = 3.0, []

    def hill(c, r, phase, k):
        t = np.linspace(0, 2 * np.pi, 160, endpoint=False)
        rr = (r - k * step) * (1 + 0.10 * np.sin(3 * t + phase) + 0.05 * np.sin(5 * t + 2 * phase))
        return Polygon(np.column_stack([c[0] + rr * np.cos(t), c[1] + 0.8 * rr * np.sin(t)])).buffer(0) if r - k * step > 2.0 else None

    for k in range(12):
        level = [hill(c, r, ph, k) for c, r, ph in hills]
        level = [p for p in level if p is not None and not p.is_empty]
        if not level:
            break
        rings.append(unary_union(level).boundary.buffer(RIB_W / 2, quad_segs=8))
    lines = unary_union(rings).intersection(box(-w, -2, w, h + 2))
    return along_y(lines, m["d"] + 20)


def road_line(m):
    w, h = m["w"], m["h"]
    from designs import bezier
    return bezier([(0.42 * w, h + 3), (0.30 * w, 0.55 * h), (-0.55 * w, 0.62 * h), (-0.52 * w, -2)], 200)


ROAD_W = 7.0
CAR_AT = 0.66       # how far along the road the car is: clear of the status light


def road(m):
    """The road: down from the lid's top right and across the front, round to the bottom left,
    the car on it at the front."""
    from designs import car, ribbon
    pts = road_line(m)
    strip = ribbon(pts, ROAD_W, ROAD_W)
    t = int(len(pts) * CAR_AT)
    d = pts[t + 1] - pts[t - 1]
    shell = car(tuple(pts[t]), np.degrees(np.arctan2(d[1], d[0])), 0.55).buffer(0.4)
    front = along_y(strip.union(shell), m["d"] + 20)
    return front


def road_grooves(m):
    """The road's lane dashes, cut back into it, and the car's outline, so the car reads."""
    from designs import car, dashes
    pts = road_line(m)
    lane = dashes(pts, ROAD_W, ROAD_W, period=7.0, on=0.5, thick=0.1, least=0.6)
    t = int(len(pts) * CAR_AT)
    d = pts[t + 1] - pts[t - 1]
    shell = car(tuple(pts[t]), np.degrees(np.arctan2(d[1], d[0])), 0.55)
    outline = shell.buffer(0.4).difference(shell)
    lane = lane.difference(shell.buffer(1.5))
    cut = along_y(unary_union([lane, outline]), m["d"] + 20)
    # only through the ribs' top half, so the grooves are shallow
    return cards.boolean("difference", [cut, pebble(m, FIT + WALL + RIB / 2)])


DESIGNS = {
    "plain": dict(name="Plain", pattern=None, badge=True, stripe=True),
    "grid": dict(name="Globe grid", pattern=grid, badge=True, stripe=True),
    "topo": dict(name="Topo map", pattern=topo, badge=True, stripe=True),
    "road": dict(name="Road wrap", pattern=road, grooves=road_grooves, badge=False, stripe=False),
}

# The colourways in two TPUs: one colour; the lid in the second colour (two prints, no colour
# change at all); or a band round the body in it (a colour change between layers, never within
# one, so no stringing). STRIPE is the band's height, mm, centred on the body's middle.
COLOURWAYS = ("mono", "lid", "stripe")
STRIPE = 5.0


def stripe_z(m):
    return (m["h"] - m["seam"]) * 0.5


def pocket_z(m):
    top = m["h"] - m["seam"] - (m["light"] + LIGHT_D if m["light"] is not None else 3.0)
    return min(top - BADGE_D / 2 - 1.0, (m["h"] - m["seam"]) * 0.45)


def badge():
    """The badge: a navy disc with the World Drive globe, the yellow road round it and a white
    dot of a car on the road, in PETG, printed face down (its colours its first layers)."""
    r = BADGE_D / 2
    disc = Point(0, 0).buffer(r, 128)
    globe = globe_art((0, 0), r * 0.62)
    road = Point(0, 0).buffer(r * 0.86, 128).difference(Point(0, 0).buffer(r * 0.72, 128))
    car = Point(r * 0.79 * np.cos(np.radians(40)), r * 0.79 * np.sin(np.radians(40))).buffer(1.1, 24)
    road = road.difference(car.buffer(GAP * 0.6))
    art = {"primary": globe, "secondary": road, "pattern": car}
    solid = cards.prisms([disc], 0.0, BADGE_T)[0]
    groups = []
    for slot, g in art.items():
        polys = logocard.tidy(g.intersection(disc.buffer(-0.5)))
        groups.append(dict(slot=slot, element="logo", face="front", mesh=logocard.solid(polys, 0.0, logocard.FACE)))
        solid = cards.boolean("difference", [solid, logocard.solid(polys, -1.0, logocard.FACE + 1.0)])
    groups.insert(0, dict(slot="body", element="body", face="body", mesh=solid))
    return logocard.finish(dict(name="", label="wd_airpods_badge", card=0, groups=groups, assembled=np.eye(4)))


def part(mesh, label, slot="body"):
    return logocard.finish(dict(name="", label=label, card=0, groups=[dict(slot=slot, element="body", face="body", mesh=mesh)],
                                assembled=np.eye(4)))


# In cards.SLOTS order (body, pattern, primary, secondary): the case's TPU is the body colour.
PALETTE = (NAVY, WHITE, BLUE, YELLOW)


def main(which):
    out_dir, prev_dir = HERE / "stl", HERE / "previews"
    out_dir.mkdir(exist_ok=True)
    prev_dir.mkdir(exist_ok=True)
    bg = (236, 238, 242)

    b = badge()
    (out_dir / "wd_airpods_badge.3mf").write_bytes(export([b], PALETTE))
    cards.plate(logocard.weld([b])).export(out_dir / "wd_airpods_badge.stl")

    for key in which:
        m = MODELS[key]
        for design, spec in DESIGNS.items():
            lid, body = shells(m, design)
            big = m["w"] + 10
            for colourway in COLOURWAYS:
                if colourway == "stripe" and not spec["stripe"]:
                    continue
                # The lid: its own colour in the "lid" colourway (the second TPU, "secondary").
                lid_slot = "secondary" if colourway == "lid" else "body"
                body_groups = [dict(slot="body", element="body", face="body", mesh=body)]
                if colourway == "stripe":
                    z = stripe_z(m)
                    band = slab(-big, big, -big, big, z - STRIPE / 2, z + STRIPE / 2)
                    body_groups = [dict(slot="body", element="body", face="body", mesh=cards.boolean("difference", [body, band])),
                                   dict(slot="secondary", element="logo", face="front", mesh=cards.boolean("intersection", [body, band]))]
                name = f"wd_airpods_{key}_{design}_{colourway}"
                lid_part = part(lid, f"{name}_lid", lid_slot)
                body_part = logocard.finish(dict(name="", label=f"{name}_body", card=0, groups=body_groups, assembled=np.eye(4)))
                # As they print: the lid upside down (its top on the bed), the body on its floor.
                flip = trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0))
                flip[2, 3] = lid.bounds[1][2]
                lift = np.eye(4)
                lift[2, 3] = -body.bounds[0][2]
                printed = [moved(lid_part, flip), moved(body_part, lift)]
                (out_dir / f"{name}.3mf").write_bytes(export(printed, TPU_PALETTE))
                if colourway == "mono":
                    cards.plate(logocard.weld(printed)).export(out_dir / f"{name}.stl")

                # On the case, the badge in its pocket, seen from the front and from an angle.
                shown, moves = [lid_part, body_part], [np.eye(4), np.eye(4)]
                if spec["badge"]:
                    on = np.eye(4)
                    on[:3, :3] = trimesh.transformations.rotation_matrix(-np.pi / 2, (1, 0, 0))[:3, :3]
                    on[:3, 3] = (0, -m["d"] / 2 - FIT - WALL + POCKET - BADGE_T, pocket_z(m))
                    shown.append(b)
                    moves.append(on)
                mesh, cols = render.coloured(shown, SHOWN_PALETTE, moves)
                render.render(mesh, prev_dir / f"{name}.png", elev=24, azim=-58, zoom=1.25, colours=cols, bg=bg)
            print(f"{m['name']}: {spec['name']} done")


def moved(p, matrix):
    """The part with each colour's mesh moved by `matrix`."""
    groups = []
    for g in p["groups"]:
        mesh = g["mesh"].copy()
        mesh.apply_transform(matrix)
        groups.append({**g, "mesh": mesh})
    return logocard.finish({**p, "groups": groups})


# The two TPUs: navy, and yellow as the second ("secondary"); the badge is PETG (PALETTE).
TPU_PALETTE = (NAVY, WHITE, BLUE, YELLOW)
SHOWN_PALETTE = TPU_PALETTE


if __name__ == "__main__":
    main(sys.argv[1:] or list(MODELS))
