"""Pressed-steel running gear for the two-axle tipper, in GIANTS coordinates."""

from math import cos, sin, sqrt, tau


AXLES = (-1.68, -3.04)
RAIL_X = .435
LEG_Z = .80


def _sweep(g, material, rings):
    """Join convex sections wound toward the end of the sweep."""
    g.face(material, rings[0][::-1])
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            g.face(material, (a[i], a[j], b[j], b[i]))
    g.face(material, rings[-1])


def _strip(g, material, x, width, sections):
    rings = []
    left, right = x - width / 2, x + width / 2
    for z, low, high in sections:
        rings.append([(left, low, z), (right, low, z),
                      (right, high, z), (left, high, z)])
    _sweep(g, material, rings)


def _frame(g):
    # Vary the web depth through the neck while keeping the deck supports level.
    stations = [
        (-4.105, 1.075, 1.395), (-3.82, .995, 1.435),
        (.77, .995, 1.435), (1.21, 1.055, 1.435),
        (1.64, 1.217, 1.435), (3.83, 1.217, 1.435),
        (4.11, 1.275, 1.405),
    ]
    for side in (-1, 1):
        x = side * RAIL_X
        _strip(g, 'frame', x, .031,
               [(z, bottom + .027, top - .027) for z, bottom, top in stations])
        _strip(g, 'frame', x, .145, [(z, bottom, bottom + .027) for z, bottom, _ in stations])
        _strip(g, 'frame', x, .145, [(z, top - .027, top) for z, _, top in stations])
        for z, y, height in [(-3.87, 1.215, .28), (-1.01, 1.215, .35),
                             (.80, 1.25, .31), (1.72, 1.326, .16), (3.52, 1.326, .16)]:
            g.box('frame', (x, y, z), (.136, height, .028), .004)
        # Two outboard pedestals per side support the resting tipper body.
        for z in (-3.95, 1.84):
            g.box('frame', (side * .718, 1.386, z), (.47, .092, .15), .012)
            g.box('rubber', (side * .924, 1.444, z), (.14, .032, .13), .008)
            _strip(g, 'frame', side * .56, .082, [
                (z - .13, 1.331, 1.355), (z - .065, 1.175, 1.355),
                (z + .065, 1.175, 1.355), (z + .13, 1.331, 1.355),
            ])
    for z, y, depth in [(-3.99, 1.275, .23), (-2.36, 1.236, .265), (-.94, 1.27, .21),
                         (.80, 1.275, .25), (1.96, 1.34, .13), (3.76, 1.34, .13)]:
        g.box('frame', (0, y, z), (.87, depth, .13), .011)

    # Flat fifth-wheel wear plate with a tapered leading edge and a stepped pin.
    plate = [(-.511, 2.45), (-.511, 3.74), (-.404, 4.00), (.404, 4.00),
             (.511, 3.74), (.511, 2.45), (.41, 2.35), (-.41, 2.35)]
    _sweep(g, 'steel', [[(x, y, z) for x, z in plate] for y in (1.212, 1.249)])
    for bottom, top, radius in [(1.191, 1.216, .038), (1.134, 1.191, .0254),
                                (1.111, 1.134, .035), (1.104, 1.111, .030)]:
        g.rod('steel', (0, bottom, 3.25), (0, top, 3.25), radius, 24)

    # Clevis cheeks straddle the cylinder's travel envelope.
    g.box('frame', (0, .427, -.45), (.63, .065, .32), .012)
    for side in (-1, 1):
        g.box('frame', (side * .244, .571, -.45), (.054, .235, .282), .027)
        g.rod('frame', (side * .27, .520, -.45), (side * .43, 1.022, -.45), .048, 8)
        g.rod('steel', (side * .278, .55, -.45), (side * .304, .55, -.45), .052, 16)


def _suspension(g):
    for z in AXLES:
        g.rod('frame', (-.692, .525, z), (.692, .525, z), .062, 20)
        for side in (-1, 1):
            x = side * RAIL_X
            g.rod('steel', (side * .50, .525, z), (side * .664, .525, z), .094, 20)
            g.rod('frame', (side * .527, .525, z), (side * .594, .525, z), .107, 24)
            # Graduated leaves, rebound strap and clamp nuts on the axle seat.
            for layer in range(6):
                length = .571 - layer * .062
                sections = []
                for step in range(11):
                    offset = length * (step / 5 - 1)
                    y = .699 + .109 * (offset / .571) ** 2 - layer * .011
                    sections.append((z + offset, y, y + .009))
                _strip(g, 'steel', x, .087, sections)
            g.box('frame', (x, .718, z), (.138, .031, .215), .006)
            g.box('frame', (x, .602, z), (.136, .064, .147), .008)
            for dx in (-.059, .059):
                g.rod('steel', (x + dx, .560, z - .078), (x + dx, .559, z + .078), .009)
                for dz in (-.078, .078):
                    g.rod('steel', (x + dx, .559, z + dz), (x + dx, .745, z + dz), .009)
                    g.rod('steel', (x + dx, .734, z + dz), (x + dx, .752, z + dz), .014, 6)
            g.rod('grey', (side * .327, .553, z + .126), (side * .454, .553, z + .126), .058, 16)
            g.rod('steel', (side * .459, .549, z + .124), (side * .504, .577, z + .021), .015)
    for side in (-1, 1):
        x = side * RAIL_X
        for z in (-1.109, -3.611):
            _strip(g, 'frame', x, .132, [
                (z - .115, .889, 1.028), (z - .070, .766, 1.028),
                (z + .070, .766, 1.028), (z + .115, .889, 1.028),
            ])
            g.rod('steel', (x - .08, .802, z), (x + .08, .802, z), .028, 12)
        _strip(g, 'frame', x, .139, [
            (-2.53, .907, 1.026), (-2.39, .741, 1.026),
            (-2.33, .741, 1.026), (-2.19, .907, 1.026),
        ])
        g.box('frame', (x, .805, -2.36), (.136, .084, .264), .026)
        g.rod('steel', (x - .082, .799, -2.36), (x + .082, .799, -2.36), .034, 12)
        g.rod('frame', (x, .629, AXLES[0]), (x, .704, -2.26), .024)
        g.rod('frame', (x, .629, AXLES[1]), (x, .704, -2.46), .024)


def _fenders(g):
    for side in (-1, 1):
        for z in AXLES:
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
                        (x, .525 + r * cos(a), z + r * sin(a))
                        for x, r in [(left, inner), (right, inner), (right, outer), (left, outer)]
                    ])
                _sweep(g, 'frame', rings)
            for offset in (-.285, .285):
                y = .525 + sqrt(.650 ** 2 - offset ** 2)
                g.box('frame', (side * .853, y + .018, z + offset), (.665, .031, .045), .006)
                g.rod('frame', (side * .477, 1.307, z + offset * 1.64),
                      (side * .873, y + .039, z + offset), .021, 8)
                g.rod('steel', (side * 1.138, y + .03, z + offset),
                      (side * 1.138, y + .045, z + offset), .013, 6)

        # The rear lamps bolt to the pressed steel mudflap carriers.
        g.box('frame', (side * .885, .805, -3.760), (.482, .201, .048), .023)
        g.box('frame', (side * .884, .741, -3.687), (.301, .047, .166), .008)
        g.rod('frame', (side * .490, 1.273, -3.451),
              (side * .928, .891, -3.744), .023, 8)
        g.box('rubber', (side * .903, .458, -3.765), (.707, .520, .027), .012)
        g.box('steel', (side * .903, .700, -3.784), (.673, .033, .018), .005)
        for x in (.618, .756, 1.014, 1.152):
            g.rod('steel', (side * x, .700, -3.793), (side * x, .700, -3.802), .009, 6)


def _reservoirs(g):
    for side in (-1, 1):
        x = side * .612
        tank = [(-.47, .059), (-.454, .094), (-.425, .119), (-.393, .128),
                (.095, .128), (.127, .119), (.156, .094), (.172, .059)]
        if side > 0:
            tank = [(z + .27, radius) for z, radius in tank]
        _sweep(g, 'frame', [
            [(x + radius * cos(a), .932 + radius * sin(a), z)
             for a in (tau * i / 24 for i in range(24))]
            for z, radius in tank
        ])
        offset = .27 if side > 0 else 0
        for z in (-.340 + offset, .035 + offset):
            g.rod('grey', (x, .932, z - .016), (x, .932, z + .016), .130, 24)
            g.box('frame', (side * .506, 1.060, z), (.210, .035, .052), .006)
        g.rod('steel', (x, .776, -.115 + offset), (x, .822, -.115 + offset), .017, 8)
        g.rod('rubber', (x, .949, .170 + offset), (side * .460, 1.013, .225 + offset), .011)
        # Exposed air lines run along the web and down to each brake chamber.
        line_x = side * .453
        g.rod('rubber', (line_x, 1.018, .24 + offset), (line_x, 1.018, -3.04), .012)
        for z in AXLES:
            run = [(line_x, 1.018, z + .225), (line_x, .883, z + .239),
                   (line_x, .766, z + .214), (side * .389, .597, z + .126)]
            for a, b in zip(run, run[1:]):
                g.rod('rubber', a, b, .008, 10)


def _rear(g):
    g.box('frame', (0, .627, -3.953), (1.057, .128, .125), .024)
    g.box('frame', (0, .682, -4.016), (.555, .174, .038), .012)
    for side in (-1, 1):
        _strip(g, 'frame', side * .435, .104, [
            (-4.005, .665, 1.232), (-3.905, .665, 1.244), (-3.84, .825, 1.244),
        ])
        g.rod('frame', (side * .423, .678, -3.898), (side * .423, 1.145, -3.271), .031, 8)
        g.rod('steel', (side * .435, .977, -3.986), (side * .435, .977, -4.012), .016, 6)
        g.rod('frame', (side * .413, .511, -3.866), (side * .413, .574, -3.904), .039, 10)

    # Cab-side service connections and one compact access step.
    g.box('frame', (0, 1.320, 4.071), (.388, .132, .067), .012)
    for x, material in [(-.116, 'red'), (-.041, 'black'), (.052, 'black'), (.124, 'amber')]:
        g.rod('steel', (x, 1.327, 4.097), (x, 1.327, 4.133), .027, 12)
        g.rod(material, (x, 1.327, 4.131), (x, 1.327, 4.144), .023, 12)
    for z in (-.741, -.323):
        g.rod('frame', (-.501, 1.121, z), (-.970, .979, z), .022, 8)
        g.rod('frame', (-.970, .979, z), (-.970, .562, z), .022, 8)
    for y in (.591, .794):
        g.box('frame', (-.975, y, -.532), (.104, .039, .467), .008)
        for z in (-.701, -.628, -.555, -.482, -.409, -.336):
            g.box('steel', (-.975, y + .020, z), (.083, .006, .012), .002)


def _landing_gear(g):
    for side in (-1, 1):
        x = side * .649
        g.box('frame', (x, .974, LEG_Z), (.184, .763, .181), .013)
        g.box('frame', (x, .602, LEG_Z), (.199, .064, .194), .008)
        g.box('frame', (side * .541, 1.172, LEG_Z), (.240, .259, .241), .014)
        for y in (1.082, 1.261):
            for z in (.717, .883):
                g.rod('steel', (side * .665, y, z), (side * .681, y, z), .015, 6)
        g.rod('frame', (x, .688, LEG_Z), (side * .436, 1.166, .446), .026, 8)
    g.rod('steel', (-.658, 1.137, LEG_Z), (.776, 1.137, LEG_Z), .022)
    g.rod('frame', (.732, 1.137, LEG_Z), (.839, 1.137, LEG_Z), .032)
    g.rod('steel', (.835, 1.137, LEG_Z), (.835, 1.012, .745), .015)
    g.rod('rubber', (.835, 1.012, .745), (.960, 1.012, .745), .022)

    g.part('Feet')
    for side in (-1, 1):
        x = side * .649
        g.box('steel', (x, .426, LEG_Z), (.122, .710, .121), .010)
        g.box('frame', (x, .106, LEG_Z), (.146, .101, .141), .019)
        g.rod('steel', (x - .081, .101, LEG_Z), (x + .081, .101, LEG_Z), .023, 12)
        g.box('frame', (x, .027, LEG_Z), (.29, .054, .30), .023)
        for z in (.702, .898):
            g.box('frame', (x, .058, z), (.228, .015, .034), .004)


def build(g):
    g.part('Chassis')
    _frame(g)
    _suspension(g)
    _fenders(g)
    _reservoirs(g)
    _rear(g)
    _landing_gear(g)
