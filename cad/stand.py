# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["cadquery>=2.5,<2.7"]
# ///
"""The stand: a base around the mic array, and a hollow neck up to screen_housing_full.py that carries the cables.

Run `uv run cad/stand.py` to write stand.step and stand_bottom.step beside this script.
Millimeters. x is right, y is back, z is up, seen from the front; the origin is the array's center on the table.
"""
from math import cos, radians, sin
from pathlib import Path

import cadquery as cq

from screen_housing import GLASS
from screen_housing_full import BACK, NECK_BOTTOM, NECK_OPENING, NECK_SCREWS, NECK_TOP, NECK_W

WALL = 2.5
GAP = 0.3  # around the bottom cover
PILOT = 1.3  # radius, for an M3 screw straight into plastic

# Screen: where the bottom edge of the glass sits
LEAN = radians(25.6)  # back from vertical, same as the reference stand
SCREEN_Y, SCREEN_Z = -20, 55

# Array, face up with its ports toward the back; Seeed's own case uses the same three screw positions
PUCK_R, PUCK_H = 55, 18
STANDOFF = 1.6  # board to the underside of the top; the LEDs are 0.95 tall
BOARD_TOP = PUCK_H - WALL - STANDOFF
ARRAY_HOLES = [(-21.35, -24.5), (21.35, -24.5), (0, 34)]
MICS = [(x, y) for x in (-33, 33) for y in (-33, 33)]

REAR = 95  # leaves 31 for the plugs behind the array
NECK_FOOT = 52  # front of the neck where it meets the base
NECK_WALL = 3
CAP = 7  # solid end of the neck, for the screws from the housing
BOTTOM_SCREWS = [(0, -49), (-27.5, 89), (27.5, 89)]

SCREEN = cq.Plane(origin=(0, SCREEN_Y + GLASS[1] / 2 * sin(LEAN), SCREEN_Z + GLASS[1] / 2 * cos(LEAN)),
                  xDir=(1, 0, 0), normal=(0, -cos(LEAN), sin(LEAN)))  # the housing's own axes, in place


def on_screen(x, y, d):
    return SCREEN.toWorldCoords((x, y, -d))


def cylinder(points, r, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).pushPoints(points).circle(r).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def make_stand():
    low, high = on_screen(0, NECK_BOTTOM, BACK), on_screen(0, NECK_TOP, BACK)
    side = [(low.y, low.z), (high.y, high.z), (REAR, PUCK_H), (REAR, 0), (NECK_FOOT, 0), (NECK_FOOT, PUCK_H)]
    half = NECK_W / 2
    s = cq.Workplane("YZ").polyline(side).close().extrude(half, both=True).union(box(-half, half, 20, REAR, 0, PUCK_H))
    s = s.union(cylinder([(0, 0)], PUCK_R, 0, PUCK_H))

    # Hollow: the neck (short of its solid end), the base under it, and the array's space
    cap = cq.Workplane(SCREEN)
    cap = cap.workplane(offset=-(BACK + CAP)).rect(300, 300).extrude(BACK + CAP)
    inner = cq.Workplane("YZ").polyline(side).close().offset2D(-NECK_WALL).extrude(half - NECK_WALL, both=True)
    s = s.cut(inner.cut(cap))
    s = s.cut(box(-half + NECK_WALL, half - NECK_WALL, 20, REAR - NECK_WALL, -1, PUCK_H - NECK_WALL))
    s = s.cut(cylinder([(0, 0)], PUCK_R - WALL, -1, PUCK_H - WALL))

    # Neck: the cable opening and the screw holes, matching the housing
    face = cq.Workplane(SCREEN).workplane(offset=-(BACK + CAP + 1))
    x0, x1, y0, y1 = NECK_OPENING
    s = s.cut(face.center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0).extrude(CAP + 2))
    s = s.cut(cq.Workplane(SCREEN).workplane(offset=-(BACK + CAP - 1)).pushPoints(NECK_SCREWS).circle(PILOT)
              .extrude(CAP))

    # Array: posts, a tube down to each mic (a foam ring closes the last 0.5), and a thin skin over the LEDs
    s = s.union(cylinder(ARRAY_HOLES, 3, BOARD_TOP, PUCK_H - 1)).union(cylinder(MICS, 3, BOARD_TOP + 0.5, PUCK_H - 1))
    s = s.cut(cylinder(MICS, 1.25, 0, PUCK_H + 1))
    s = s.cut(cylinder([(0, 0)], 42.5, PUCK_H - WALL, PUCK_H - 0.8).cut(cylinder([(0, 0)], 37.5, 0, PUCK_H)))
    s = s.cut(cylinder(ARRAY_HOLES, 0.85, 0, PUCK_H - 0.8))
    s = s.cut(box(-PUCK_R - 1, PUCK_R + 1, -4.5, 4.5, BOARD_TOP - 5.3, BOARD_TOP + 0.2))  # buttons

    # Bottom cover's posts, and notches that let power and aux out without passing their plugs through
    for x, y in BOTTOM_SCREWS:
        post = box(x - 4, x + 4, y - 4, y + 4, WALL, 5.5 if y < 0 else 12)
        s = s.union(post.intersect(cylinder([(0, 0)], PUCK_R - 1, 0, PUCK_H)) if y < 0 else post)
    s = s.cut(cylinder(BOTTOM_SCREWS, PILOT, 0, 10))
    for x in (-10, 10):
        s = s.cut(box(x - 3.5, x + 3.5, REAR - 4, REAR + 1, -1, WALL + 5))
    return s


def make_bottom():
    half = NECK_W / 2 - NECK_WALL - GAP
    b = cylinder([(0, 0)], PUCK_R - WALL - GAP, 0, WALL).union(box(-half, half, 20, REAR - NECK_WALL - GAP, 0, WALL))
    return b.cut(cylinder(BOTTOM_SCREWS, 1.7, 0, WALL))


PARTS = {"stand": make_stand, "stand_bottom": make_bottom}

if __name__ == "__main__":
    for name, make in PARTS.items():
        part = make()
        assert part.val().isValid() and part.solids().size() == 1, f"{name} isn't one valid solid"
        cq.exporters.export(part, str(Path(__file__).with_name(f"{name}.step")))
        b = part.val().BoundingBox()
        print(f"{name}: {b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm, {part.val().Volume() / 1000:.0f} cm3")
