"""Shared 1:1 gridline calibration constants and door specs for Lakefront Type D2.

Calibrated against floor plan.png dimension ticks (wall centerline to centerline):
  Top 9000 mm ticks:   x = 46.5 .. 493.5  (447.0 px)
  Right 10778 mm ticks: y = 91.0 .. 626.0 (535.0 px)
Both axes agree to 0.06% (~20.14 mm/px).
"""

GRID_W, GRID_D = 9.0, 10.778
HEIGHT, BATH_HEIGHT = 2.95, 2.55
TICK_X1, TICK_X2 = 46.5, 493.5
TICK_Y1, TICK_Y2 = 91.0, 626.0
SX = GRID_W / (TICK_X2 - TICK_X1)
SY = GRID_D / (TICK_Y2 - TICK_Y1)
ORIGIN_PX, ORIGIN_PY = 42.0, 631.0
FLOOR_TOP = 0.035


def X(px):
    return (px - ORIGIN_PX) * SX


def Y(py):
    return (ORIGIN_PY - py) * SY


def P(px, py, z=0.0):
    return (X(px), Y(py), z)


DOOR_SPECS = [
    dict(name='Entrance', axis='x', a=55, b=111, fixed=553.5, hinge='start', angle=0, inward=1, height=2.20, entrance=True),
    dict(name='Bedroom 2', axis='x', a=294, b=334, fixed=285.5, hinge='end', angle=76, inward=1),
    dict(name='Bedroom 3', axis='x', a=294, b=334, fixed=347.5, hinge='end', angle=76, inward=-1),
    dict(name='Master bedroom', axis='y', a=294, b=339, fixed=402.0, hinge='end', angle=77, inward=1),
    dict(name='Bath 2', axis='x', a=353, b=389, fixed=347.5, hinge='start', angle=72, inward=-1),
    dict(name='Master bath', axis='x', a=426, b=464, fixed=347.5, hinge='start', angle=72, inward=-1),
    dict(name='Yard', axis='y', a=533, b=574, fixed=277.0, hinge='end', angle=75, inward=1),
    dict(name='A-C compartment', axis='y', a=99, b=134, fixed=177.5, hinge='start', angle=0, inward=-1),
]
