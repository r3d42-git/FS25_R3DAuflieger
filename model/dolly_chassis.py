"""R3D tandem converter dolly in road coordinates, Y up, Z forward."""
from math import cos, radians, sin, sqrt

import dolly_drawbar as drawbar
import model
from chassis import _strip, _sweep
AXLES = (.68, -.68)
SADDLE = (0, 1.212, .12)
LAMP_OFFSET = 2.39
TARGETS = {
    'airDoubleRed': (-.22, 1.17, 1.88),
    'airDoubleYellow': (.22, 1.17, 1.88),
    'electric01': (.076, 1.17, 1.88),
    'electric02': (-.076, 1.17, 1.88),
}


def _frame(g, hangers):
    for side in (-1, 1):
        x = side*.414
        for y, h, width in ((.9927, .022, .125), (.878, .208, .028), (.763, .022, .125)):
            g.box('frame', (x, y, .2475), (width, h, 3.385), .003)
        for z in (-1.401, *hangers, 1.88):
            g.box('frame', (x, .878, z), (.118, .21, .023), .003)
        for z in (-1.401, 1.88):
            g.box('frame', (x, .88, z), (.123, .211, .084), .006)
            for y in (.817, .94):
                g.rod('steel', (side*.472, y, z), (side*.489, y, z), .014, 6)
    for z in (-1.398, -.70, .80, 1.88):
        g.box('frame', (0, .881, z), (.808, .183, .092), .01)


def _saddle(g):
    # The cast horns descend behind the bearing. Build the two halves in
    # longitudinal sections so the throat stays open down to the mounting bed.
    _, top, pivot = SADDLE
    g.box('steel', (0, 1.019, pivot), (.947, .032, .896), .009)
    stations = [(-.535, .262, .354, .086), (-.516, .245, .379, .077),
                (-.292, .132, .391, .009), (-.224, .104, .391, 0),
                (-.072, .045, .391, 0), (0, .045, .391, 0)]
    for angle in range(10, 91, 10):
        a = radians(angle)
        stations.append((.045*sin(a), .045*cos(a), .391, 0))
    for angle in range(5, 90, 5):
        a = radians(angle)
        stations.append((.045+.327*sin(a), 0, .391*cos(a), 0))
    for side in (-1, 1):
        # Drilled mounting runners with pedestal cheeks and transverse pivot.
        x = side*.329
        g.box('grey', (x, 1.049, pivot), (.201, .030, .81), .008)
        for dz in (-.348, -.238, .238, .348):
            for dx in (-.062, .062):
                g.rod('steel', (x+dx, 1.061, pivot+dz), (x+dx, 1.079, pivot+dz), .017, 6)
        _strip(g, 'grey', x, .135, [(pivot+dz, 1.06, h) for dz, h in (
            (-.208, 1.075), (-.086, 1.153), (.086, 1.153), (.208, 1.075))])
        for mat, end, radius in (('steel', .413, .048), ('grey', .421, .033), ('steel', .43, .018)):
            g.rod(mat, (side*.253, 1.117, pivot), (side*end, 1.117, pivot), radius, 16)
        rings = []
        for dz, inner, outer, drop in stations:
            l, r = sorted((side*inner, side*outer))
            y = top-drop-.001
            rings.append([(x, y+h, pivot+dz) for x, h in (
                (l, -.054), (l+.008, -.062), (r-.008, -.062), (r, -.054),
                (r, -.006), (r-.006, 0), (l+.006, 0), (l, -.006))])
        _sweep(g, 'grey', rings)
        # Polished contact tracks follow the flare of the entry ramps.
        for start, width in ((.018, .029), (.077, .012)):
            strips = []
            for dz, inner, outer, drop in stations[:6]:
                if inner+start+width >= outer:
                    continue
                left, right = sorted((side*(inner+start), side*(inner+start+width)))
                strips.append([(x, top-drop+h, pivot+dz) for x, h in
                               ((left, -.006), (right, -.006), (right, 0), (left, 0))])
            _sweep(g, 'steel', strips)
    # Complete the short straight nose between the last two arc endpoints.
    g.box('grey', (0, top-.032, pivot+.372), (.068, .061, .016), .005)
    # Offset safety latch and pull handle on the driver's side.
    g.rod('steel', (.182, 1.131, pivot-.187), (.526, 1.11, pivot-.242), .011)
    g.rod('steel', (.525, 1.11, pivot-.242), (.525, 1.11, pivot-.104), .011)
    g.rod('red', (.525, 1.11, pivot-.212), (.525, 1.11, pivot-.097), .016)
    g.box('grey', (.376, 1.133, pivot-.22), (.072, .059, .055), .006)


def _bridge(g):
    # Rear-facing sockets on the forward crossmember, above the draw tubes.
    z = TARGETS['airDoubleRed'][2]
    g.box('frame', (0, 1.17, z+.068), (.617, .105, .042), .011)
    for s in (-1, 1):
        g.rod('frame', (s*.412, .974, z), (s*.278, 1.174, z+.068), .025, 8)
        g.rod('steel', (s*.276, 1.17, z+.036), (s*.276, 1.17, z+.06), .012, 6)
    for name, (x, y, z) in TARGETS.items():
        color = {'airDoubleRed': 'red', 'airDoubleYellow': 'amber'}.get(name, 'black')
        g.rod('steel', (x, y, z+.02), (x, y, z+.103), .039, 6)
        g.rod(color, (x, y, z), (x, y, z+.025), .033, 20)
        g.rod('rubber', (x, y, z-.001), (x, y, z+.005), .021, 16)
        # Crimped tails turn down behind the rack, then into the front beam.
        g.rod('grey', (x, y, z+.098), (x, y, z+.138), .019, 12)
        path = [(x, y, z+.132), (x, y-.015, z+.163), (x, y-.051, z+.173),
                (x, .995, z+.118), (x, .922, z+.025)]
        for a, b in zip(path, path[1:]):
            g.rod('rubber', a, b, .012, 10)


def wheel_arch(g, side, z, material='frame', center_y=.525):
    # The rolled edges clear the largest tyres at full bump.
    for x1, x2, inner, outer in [
        (.544, 1.266, .644, .650), (.539, .551, .637, .655),
        (1.253, 1.275, .637, .655),
    ]:
        left, right = sorted((side * x1, side * x2))
        rings = []
        for i in range(33):
            a = -1.32 + 2.64 * i / 32
            rings.append([
                (x, center_y + r * cos(a), z + r * sin(a))
                for x, r in [(left, inner), (right, inner), (right, outer), (left, outer)]
            ])
        _sweep(g, material, rings)

def _guards(g):
    # Four separate SK 30 pressings. The dolly carries the brackets from
    # below the saddle instead of from the tipper's upper frame rails.
    # Allow for the bottom of the SK 30 bolster when the saddle is turned.
    center_y = .513
    for side in (-1, 1):
        for z in AXLES:
            wheel_arch(g, side, z, 'panel', center_y)
            for offset in (-.285, .285):
                y = center_y + sqrt(.650**2-offset**2)
                g.box('frame', (side*.853, y+.018, z+offset), (.665, .031, .045), .006)
                g.rod('frame', (side*.411, .921, z+offset),
                      (side*.527, y+.018, z+offset), .02, 12)
                g.rod('steel', (side*1.138, y+.03, z+offset),
                      (side*1.138, y+.045, z+offset), .013, 6)


def _rear(g):
    # Plate bracket and two short arms behind the mudguards.
    g.box('frame', (0, .627, -1.513), (1.057, .128, .125), .024)
    g.box('frame', (0, .682, -1.576), (.555, .174, .038), .012)
    for s in (-1, 1):
        _strip(g, 'frame', s*.414, .104, [
            (-1.565, .665, .713), (-1.432, .665, .932), (-1.337, .81, .932)])
        g.box('frame', (s*.885, .805, -1.320), (.482, .201, .048), .023)
        g.box('frame', (s*.784, .762, -1.285), (.766, .065, .069), .009)
        g.rod('frame', (s*.44, .928, -1.23), (s*1.067, .817, -1.308), .023, 8)
        g.box('rubber', (s*.903, .458, -1.325), (.707, .520, .027), .012)
        g.box('steel', (s*.903, .700, -1.344), (.673, .033, .018), .005)
        g.box('black', (s*1.067, .560, -1.346), (.205, .165, .019), .008)
        for x in (.618, .756, 1.014, 1.152):
            g.rod('steel', (s*x, .700, -1.353), (s*x, .700, -1.362), .009, 6)


def build(g):
    hangers = (AXLES[-1]-drawbar.SPRING_HALF, 0, AXLES[0]+drawbar.SPRING_HALF)
    drawbar._front(g)
    _frame(g, hangers)
    drawbar._suspension(g, AXLES, hangers, 0)
    g.part('Saddle')
    _saddle(g)
    g.part('Chassis')
    _bridge(g)
    _guards(g)
    drawbar.shifted(g, _rear, LAMP_OFFSET-2.44)
    drawbar.shifted(g, model.lamps, LAMP_OFFSET)
    drawbar._jack(g)
