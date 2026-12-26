# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["cadquery>=2.5,<2.7"]
# ///
"""The housing on the back of the screen: a shallow tray against the glass, with a raised box around the Pi.

Run `uv run cad/screen_housing.py` to write screen_housing.step beside this script.
Millimeters, seen from the front in landscape: x is right, y is up, and depth d runs back from the front of the
glass (z = -d). The origin is the middle of the glass.
"""
from pathlib import Path

import cadquery as cq

WALL = 2.0
CORNER = 8  # same as the glass

# Screen
GLASS = (189.32, 120.24)
GLASS_BACK = 0.7
SCREWS = [(x, y) for x in (-70, 70) for y in (-35.35, 35.35)]
BOSS = 9.46  # depth of the screw bosses' faces
FLOOR = 10.5  # the tray's inside; the screen's other parts end by 9.2, except the Pi's mounts
CHAMFER = 4.5  # must stay under CORNER

# Pi, on the screen's back with its power edge down
PI_BACK = 14.96  # depth of the board's underside
PI_X = -1.2  # x of the board's middle; the Pi's own x runs the other way
USB_SIDE, SD_SIDE, PORT_SIDE, GPIO_SIDE = -44.2, 47.3, -28.5, 34.0  # inside of each wall
BOX_BACK = 34.5  # the USB ports end at 32.9
BOX_CHAMFER = 2

# Openings in the power edge: middle and width along the Pi, and how far above its underside
PORTS = {"power": (-31.9, 12, 7.5), "hdmi": (-10.6, 22, 11.0), "audio": (11.1, 12, 10.5)}


def block(x0, x1, y0, y1, d0, d1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, d1 - d0, centered=False).translate((x0, y0, -d1))


def tray(inset, d0, d1, chamfer):
    w, h = GLASS[0] / 2 - inset, GLASS[1] / 2 - inset
    return block(-w, w, -h, h, d0, d1).edges("|Z").fillet(CORNER - inset).faces("<Z").edges().chamfer(chamfer)


def pi_box(grow, d1, chamfer):
    b = block(USB_SIDE - grow, SD_SIDE + grow, PORT_SIDE - grow, GPIO_SIDE + grow, FLOOR, d1)
    return b.edges("|Z").fillet(2 + grow).faces("<Z").edges().chamfer(chamfer)


def make():
    h = tray(0, GLASS_BACK, FLOOR + WALL, CHAMFER).union(pi_box(WALL, BOX_BACK + WALL, BOX_CHAMFER))
    h = h.cut(tray(WALL, 0, FLOOR, CHAMFER - 1)).cut(pi_box(0, BOX_BACK, BOX_CHAMFER - 1))

    # Screws come in from the back, through pads that meet the bosses
    at = cq.Workplane("XY", origin=(0, 0, -(FLOOR + WALL))).pushPoints(SCREWS)
    h = h.union(at.circle(4).extrude(FLOOR + WALL - BOSS)).cut(at.circle(1.6).extrude(WALL + 2))
    h = h.cut(at.circle(3).extrude(1))

    # The connectors stick out past the board, so each opening runs to the front for the housing to slide on
    for middle, width, top in PORTS.values():
        x = PI_X - middle
        h = h.cut(block(x - width / 2, x + width / 2, PORT_SIDE - WALL - 0.5, PORT_SIDE + 1, FLOOR - 1, PI_BACK + top))
    h = h.cut(block(USB_SIDE - WALL - 0.5, USB_SIDE + 1, -26.8, 27.7, FLOOR - 1, PI_BACK + 18.7))
    h = h.cut(block(SD_SIDE - 1, SD_SIDE + WALL + 1, -12, 12, FLOOR + WALL, PI_BACK + 9))  # SD card

    vents = cq.Workplane("XY", origin=(0, 0, -(BOX_BACK + WALL))).pushPoints([(x, 3) for x in range(-30, 41, 7)])
    return h.cut(vents.slot2D(40, 3, 90).extrude(WALL))


if __name__ == "__main__":
    part = make()
    assert part.val().isValid() and part.solids().size() == 1, "the housing isn't one valid solid"
    cq.exporters.export(part, str(Path(__file__).with_suffix(".step")))
    b = part.val().BoundingBox()
    print(f"{b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm, {part.val().Volume() / 1000:.0f} cm3")
