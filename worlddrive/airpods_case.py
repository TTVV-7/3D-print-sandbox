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
from shapely.geometry import Point, box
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
    m = cards.prisms([poly], -depth / 2, depth)[0]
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


def shells(m):
    """The lid shell and the body shell, as they sit on the case."""
    inner, outer = pebble(m, FIT), pebble(m, FIT + WALL)
    shell = cards.boolean("difference", [outer, inner])
    big = m["w"] + 10
    split = m["h"] - m["seam"]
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
    pz = pocket_z(m)
    pocket = along_y(Point(0, pz).buffer(BADGE_D / 2 + 0.15, 96), 2 * POCKET)
    cuts.append(pocket.apply_translation((0, -m["d"] / 2 - FIT - WALL, 0)))
    body = cards.boolean("difference", [body, *cuts])
    return lid, body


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


def part(mesh, label):
    return logocard.finish(dict(name="", label=label, card=0, groups=[dict(slot="body", element="body", face="body", mesh=mesh)],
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
        lid, body = shells(m)
        # As they print: the lid upside down (its top on the bed), the body standing on its floor.
        lid_flat = lid.copy()
        lid_flat.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
        lid_flat.apply_translation((0, 0, -lid_flat.bounds[0][2]))
        parts = [part(lid_flat, f"wd_airpods_{key}_lid"), part(body.copy().apply_translation((0, 0, -body.bounds[0][2])), f"wd_airpods_{key}_body")]
        (out_dir / f"wd_airpods_{key}_case.3mf").write_bytes(export(parts, PALETTE))
        cards.plate(parts).export(out_dir / f"wd_airpods_{key}_case.stl")

        # On the case, with the badge in its pocket, seen from the front.
        on = np.eye(4)
        on[:3, :3] = trimesh.transformations.rotation_matrix(-np.pi / 2, (1, 0, 0))[:3, :3]
        on[:3, 3] = (0, -m["d"] / 2 - FIT - WALL + POCKET - BADGE_T, pocket_z(m))
        shown = [part(lid, "lid"), part(body, "body"), b]
        mesh, cols = render.coloured(shown, PALETTE, [np.eye(4), np.eye(4), on])
        render.render(mesh, prev_dir / f"wd_airpods_{key}_case.png", elev=12, azim=-90, zoom=1.25, colours=cols, bg=bg)
        render.render(mesh, prev_dir / f"wd_airpods_{key}_case_angle.png", elev=28, azim=-55, zoom=1.25, colours=cols, bg=bg)
        x0, y0, z0 = np.minimum(lid.bounds[0], body.bounds[0])
        x1, y1, z1 = np.maximum(lid.bounds[1], body.bounds[1])
        print(f"{m['name']}: case {x1 - x0:.1f} x {z1 - z0:.1f} x {y1 - y0:.1f} mm (w x h x d), "
              f"lid {m['seam'] - SEAM_GAP / 2:.1f} mm, badge at {pocket_z(m):.1f} mm up")


if __name__ == "__main__":
    main(sys.argv[1:] or list(MODELS))
