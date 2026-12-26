# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["cadquery>=2.5,<2.7"]
# ///
"""The other housing for the back of the screen: one smooth, full-depth back instead of a tray and a box.

Run `uv run cad/screen_housing_full.py` to write screen_housing_full.step beside this script.
Same axes and measurements as screen_housing.py.
"""
from pathlib import Path

import cadquery as cq

from screen_housing import BOSS, BOX_BACK, CORNER, FLOOR, GLASS, GLASS_BACK, SCREWS, WALL, block

BACK = BOX_BACK + WALL
BEVEL = 10  # 45 degrees, around the back
SEAT = FLOOR + WALL - 1  # depth the screw heads sit at, same as the shallow housing
WELL = 4  # radius of the screwdriver holes

# Where the stand's neck meets the back, below the Pi: every cable goes through the opening, and the screws go in from
# the inside before the housing goes on the screen
NECK_W, NECK_BOTTOM, NECK_TOP = 68, -49.5, -14.5
NECK_OPENING = (-20, 20, -47, -30)
NECK_SCREWS = [(x, y) for x in (-27, 27) for y in (-44, -20)]


def body(inset, d0, d1, straight):
    """The outline of the glass from d0 to straight, then beveled in at 45 degrees to d1."""
    w, h, r = GLASS[0] - 2 * inset, GLASS[1] - 2 * inset, CORNER - inset
    b = block(-w / 2, w / 2, -h / 2, h / 2, d0, straight).edges("|Z").fillet(r)
    cut = d1 - straight
    front = cq.Sketch().rect(w, h).vertices().fillet(r)
    back = cq.Sketch().rect(w - 2 * cut, h - 2 * cut).vertices().fillet(r / 2)
    return b.union(cq.Workplane("XY", origin=(0, 0, -straight)).placeSketch(
        front, back.moved(cq.Location(cq.Vector(0, 0, -cut)))).loft())


def make():
    h = body(0, GLASS_BACK, BACK, BACK - BEVEL)
    h = h.cut(body(WALL, 0, BOX_BACK, BACK - BEVEL - WALL * (2**0.5 - 1)))

    # Screws: a tube from each boss to the back, wide enough for the head and a screwdriver
    at = cq.Workplane("XY", origin=(0, 0, -BACK)).pushPoints(SCREWS)
    h = h.union(at.circle(WELL + WALL).extrude(BACK - BOSS))
    h = h.cut(at.circle(WELL).extrude(BACK - SEAT)).cut(at.circle(1.6).extrude(BACK))

    x0, x1, y0, y1 = NECK_OPENING
    h = h.cut(block(x0, x1, y0, y1, BOX_BACK - 1, BACK + 1).edges("|Z").fillet(3))
    h = h.cut(cq.Workplane("XY", origin=(0, 0, -BACK)).pushPoints(NECK_SCREWS).circle(1.7).extrude(WALL))

    vents = cq.Workplane("XY", origin=(0, 0, -BACK)).pushPoints([(x, 10) for x in range(-30, 41, 7)])
    return h.cut(vents.slot2D(36, 3, 90).extrude(WALL))


if __name__ == "__main__":
    part = make()
    assert part.val().isValid() and part.solids().size() == 1, "the housing isn't one valid solid"
    cq.exporters.export(part, str(Path(__file__).with_suffix(".step")))
    b = part.val().BoundingBox()
    print(f"{b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm, {part.val().Volume() / 1000:.0f} cm3")
