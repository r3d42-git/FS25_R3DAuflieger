"""Common dimensions and motion for the I3D, XML and Blender inspection views."""
from math import atan2, cos, degrees, dist, radians, sin
from xml.etree import ElementTree as ET

from box_body import PIVOTS

PIN = (0, 1.212, 3.25)
ORIGIN = (0, 0, 0)
RAM = (0, .55, -.45)
EYE = (0, 1.532, -.45)
STAGES = 4
ANGLE = 42
SWING = 57
RELEASE = .6
DURATION = 12
GATE_OPEN = 6.0
FLOW_START = 4.2
FLOW_RISE = 3.0
LIFT_STEPS = 32
SEAT = 1.405
PINS = {'Rear': (0, SEAT, -4.10), 'Left': (1.17, SEAT, 0), 'Right': (-1.17, SEAT, 0)}
CATCH = {'Rear': (0, 1.584, -4.271), 'Left': (1.271, 1.584, 0), 'Right': (-1.271, 1.584, 0)}
TOP = ('TopBed', 'TopLeft', 'TopRight', 'TopRear')
# All collision bodies use unscaled box geometry at their own local origins.
# The dynamic root uses absolute coordinates because its origin is road level.
COLLISIONS = {
    'root': (None, (0, 1.335, 0), (.97, .175, 8.08)),
    'crossmember': ('root', (0, 1.11, -1.51), (1.04, .255, 4.93)),
    'underRun': ('root', (0, .75, -3.94), (1.06, .38, .14)),
    'supportL': ('Feet', (.649, .245, .8), (.207, .49, .233)),
    'supportR': ('Feet', (-.649, .245, .8), (.207, .49, .233)),
    'floor': ('Bed', (0, 1.585, 0), (2.40, .13, 8.40)),
    'exactFillRootNode': ('Bed', (0, 3.14, 0), (2.37, .36, 8.36)),
}
for side, sign in [('Left', 1), ('Right', -1), ('Rear', -1), ('Front', 1)]:
    long = side in ('Left', 'Right')
    x, z = (sign*1.225, 0) if long else (0, sign*4.225)
    for high, height, y in (('', 1.48, 2.395), ('Upper', .49, 3.39)):
        parent = 'Bed' if high or side == 'Front' else 'leaf'+side
        COLLISIONS['wall'+high+side] = (parent, (x, y, z),
                                         (.05, height, 8.40) if long else (2.40, height, .05))


def vec(v):
    return ' '.join(f'{x:.7g}' for x in v)


def delta(a, b):
    return tuple(x-y for x, y in zip(a, b))


def turn(side, angle):
    if side == 'Rear':
        return (angle, 0, 0)
    return (0, 0, angle if side == 'Left' else -angle)


def ram_pose(side, fraction):
    """Angle and travel per telescopic section to follow the rotating socket."""
    ox, oy, oz = PINS[side]
    dx, dy, dz = delta(EYE, PINS[side])
    rx, _, rz = map(radians, turn(side, -ANGLE*fraction))
    target = (ox + cos(rz)*dx - sin(rz)*dy,
              oy + sin(rz)*dx + cos(rz)*cos(rx)*dy - sin(rx)*dz,
              oz + sin(rx)*dy + cos(rx)*dz)
    x, y, z = delta(target, RAM)
    rotation = (degrees(atan2(z, y)), 0, -degrees(atan2(x, y)))
    return rotation, (dist(target, RAM) - dist(RAM, EYE))/STAGES


def lift(t):
    """Ease into both end stops, especially the last part of lowering."""
    return t*t*(3-2*t)


def door_fraction(seconds):
    return max(0, min(1, (seconds-RELEASE)/(GATE_OPEN-RELEASE)))


def animate(animation, side):
    # The lock shaft clears the lower trunnions first. Closing reverses this order.
    parts = []
    def part(node, start, end, kind, a, b):
        parts.append(ET.Element('part', node=node, startTime=f'{start:.6g}', endTime=f'{end:.6g}',
                                **{'start'+kind: vec(a), 'end'+kind: vec(b)}))
    part('lock'+side, 0, RELEASE, 'Rot', ORIGIN, turn(side, -108))
    # The stream starts low under the partly opened gate.
    part(side, RELEASE, GATE_OPEN, 'Rot', ORIGIN, turn(side, SWING))
    # The bed and its ram must use the very same eased angles and times.
    for i in range(LIFT_STEPS):
        u, v = i/LIFT_STEPS, (i+1)/LIFT_STEPS
        start, end = [RELEASE + t*(DURATION-RELEASE) for t in (u, v)]
        a, b = lift(u), lift(v)
        part('tip'+side, start, end, 'Rot', turn(side,-ANGLE*a), turn(side,-ANGLE*b))
        ra, ta = ram_pose(side, a)
        rb, tb = ram_pose(side, b)
        part('Ram', start, end, 'Rot', ra, rb)
        for stage in range(1, STAGES+1):
            part('Tube'+str(stage), start, end, 'Trans', (0, ta, 0), (0, tb, 0))
    animation.extend(parts)
