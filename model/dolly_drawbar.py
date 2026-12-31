"""Authored drawbar, suspension and support shared with the R3D trailer pack."""
from math import cos, sin, tau

from mathutils import Vector

from chassis import _strip, _sweep
from geometry import Geometry

SPRING_HALF = .57
LEG_Z = 2.60
EYE = (0, .825, 3.98)
PORTS = {
    'airDoubleRed': (.152, 1.046, 3.246),
    'airDoubleYellow': (.076, 1.046, 3.246),
    'electric': (0, 1.046, 3.246),
    'hydraulicIn': (-.076, 1.046, 3.246),
    'hydraulicOut': (-.152, 1.046, 3.246),
}


def _tongue(g):
    for s in (-1, 1):
        # Taper the rectangular draw tubes at the bolted nose forging.
        _sweep(g, 'frame', [
            [(s*x+dx, y+dy, z) for dx, dy in (
                (-w, -h+.009), (-w+.009, -h), (w-.009, -h), (w, -h+.009),
                (w, h-.009), (w-.009, h), (-w+.009, h), (-w, h-.009))]
            for z, x, y, w, h in ((1.94, .414, .874, .061, .115),
                                  (2.31, .341, .825, .058, .092),
                                  (3.53, .088, .825, .053, .078),
                                  (3.69, .054, .825, .052, .070))
        ])
        for z in (2.04, 2.20):
            x = .414-(z-1.94)*.197+.059
            for y in (.806, .909):
                g.rod('steel', (s*x, y, z), (s*(x+.015), y, z), .014, 6)
    g.box('frame', (0, .825, 3.681), (.23, .169, .066), .008)
    g.box('steel', (0, .825, 3.728), (.196, .151, .029), .006)
    for x in (-.073, .073):
        for y in (.779, .871):
            g.rod('steel', (x, y, 3.74), (x, y, 3.76), .015, 6)
    g.rod('steel', (0, .825, 3.74), (0, .825, 3.812), .054, 24)
    g.rod('steel', (0, .825, 3.80), (0, .825, 3.945), .031, 24)
    # A turned annulus, clear of the 38 mm coupling pin and flared jaws.
    profile = [(.025, -.020), (.029, -.024), (.055, -.024), (.063, -.016),
               (.063, .016), (.055, .024), (.029, .024), (.025, .020)]
    for i in range(40):
        a, b = tau*i/40, tau*(i+1)/40
        for j, p in enumerate(profile):
            q = profile[j-1]
            g.face('steel', [(r*cos(t), EYE[1]+h, EYE[2]+r*sin(t))
                             for (r, h), t in ((q, a), (p, a), (p, b), (q, b))])


def _services(g):
    for s in (-1, 1):
        g.box('frame', (s*.151, .955, 3.186), (.041, .137, .048), .006)
    g.box('frame', (0, 1.046, 3.186), (.397, .095, .042), .009)
    for name, (x, y, z) in PORTS.items():
        color = {'airDoubleRed': 'red', 'airDoubleYellow': 'amber',
                 'electric': 'black'}.get(name, 'steel')
        g.rod('steel', (x, y, 3.152), (x, y, 3.222), .028, 6)
        g.rod(color, (x, y, 3.221), (x, y, z), .022, 16)
        # Bundle the fixed tails down each arm, leaving the jack clear.
        s = 1 if x >= 0 else -1
        dx = abs(x)*.32
        path = [(x, y, 3.154), (x, 1.026, 3.063), (s*(.189+dx), .930, 2.92),
                (s*(.320+dx), .930, 2.31), (s*(.366+dx), .941, 2.05),
                (s*(.366+dx), .912, 1.90)]
        for a, b in zip(path, path[1:]):
            g.rod('rubber', a, b, .009, 10)


def _suspension(g, axles, hangers, extension):
    for z in axles:
        g.rod('frame', (-.692, .525, z), (.692, .525, z), .060, 16)
        for s in (-1, 1):
            x = s*.414
            g.rod('steel', (s*.50, .525, z), (s*.666, .525, z), .094, 20)
            g.rod('frame', (s*.527, .525, z), (s*.594, .525, z), .107, 24)
            # Graduated leaves sit above the axle on a clamped saddle.
            for layer in range(5):
                sections = []
                for i in range(-5, 6):
                    d = (SPRING_HALF-.065*layer)*i/5
                    y = .645+.048*(d/SPRING_HALF)**2-.011*layer
                    sections.append((z+d, y, y+.009))
                _strip(g, 'steel', x, .087, sections)
            g.box('frame', (x, .592, z), (.132, .031, .152), .005)
            g.box('frame', (x, .666, z), (.138, .026, .193), .005)
            g.box('frame', (x, .466, z), (.136, .021, .185), .005)
            for dx in (-.055, .055):
                for dz in (-.076, .076):
                    g.rod('steel', (x+dx, .466, z+dz), (x+dx, .692, z+dz), .009, 8)
                    g.rod('steel', (x+dx, .677, z+dz), (x+dx, .695, z+dz), .014, 6)
            # Diaphragm chamber, retaining band, slack adjuster and air feed.
            for mat, start, end, r in [('grey', .302, .438, .064), ('steel', .36, .372, .069),
                                       ('steel', .435, .495, .014)]:
                g.rod(mat, (s*start, .525, z+.155), (s*end, .525, z+.155), r, 16)
            g.rod('frame', (s*.489, .525, z+.155), (s*.507, .525, z), .019)
            g.rod('rubber', (s*.307, .525, z+.155), (s*.29, .644, z+.236), .009)
            g.rod('rubber', (s*.29, .644, z+.236), (s*.391, .803, z+.246), .009)
    for s in (-1, 1):
        x = s*.414
        for z, w in zip(hangers, (.068, *(.156 for _ in hangers[1:-1]), .068)):
            _strip(g, 'frame', x, .133, [(z-w-.055, .742, .786), (z-w, .666, .786),
                                         (z+w, .666, .786), (z+w+.055, .742, .786)])
            g.rod('steel', (x-.084, .699, z), (x+.084, .699, z), .028, 12)
        g.rod('rubber', (s*.391, .803, -1.24-extension), (s*.391, .803, 1.43+extension), .011)
    # Transverse air reservoir slung between the forward hangers.
    reservoir = 1.43+extension
    g.rod('frame', (-.332, .639, reservoir), (.332, .639, reservoir), .121, 24)
    for s in (-1, 1):
        g.rod('grey', (s*.202, .639, reservoir), (s*.234, .639, reservoir), .125, 24)
        g.box('frame', (s*.218, .763, reservoir), (.341, .042, .078), .006)
        g.rod('rubber', (s*.312, .639, 1.43), (s*.391, .803, 1.43), .011)


def _jack(g):
    z = LEG_Z
    g.box('frame', (0, .824, z), (.534, .145, .163), .008)
    g.box('frame', (0, .763, z), (.139, .498, .141), .009)
    g.box('frame', (0, .534, z), (.156, .048, .154), .006)
    g.rod('steel', (0, .95, z), (.193, .95, z), .017)
    g.rod('steel', (.191, .95, z), (.191, 1.071, z), .012)
    g.rod('rubber', (.186, 1.071, z), (.298, 1.071, z), .019)
    g.part('Feet')
    g.box('steel', (0, .304, z), (.102, .504, .102), .006)
    g.box('frame', (0, .060, z), (.132, .084, .129), .011)
    g.rod('steel', (-.074, .066, z), (.074, .066, z), .018)
    g.box('frame', (0, .014, z), (.20, .028, .22), .008)


def _front(g):
    g.part('Chassis')
    _tongue(g)
    _services(g)


def shifted(g, make_parts, dz):
    if dz == 0:
        make_parts(g)
        return
    assembly = Geometry()
    assembly.part('Chassis')
    make_parts(assembly)
    shift = Vector((0, 0, dz))
    for group, tris in assembly.parts.items():
        g.parts[group].extend((a+shift, b+shift, c+shift, n) for a,b,c,n in tris)
