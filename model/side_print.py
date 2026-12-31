"""Planar artwork for the SK 30. Units are metres in an outside reader's view."""
from math import acos, cos, hypot, pi, sin, tau

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from box_body import SIDE_RIBS

INK = {'printInk': (.009, .011, .014), 'printRed': (.79, .027, .006)}

# Drawn in a 100-unit cap height. Counters are separate inner contours.
LETTERS = {
    'R': [[(0,0),(0,100),(48,100),(60,98),(69,93),(75,84),(77,71),(75,60),
           (70,51),(61,44),(54,42),(79,0),(53,0),(32,38),(22,38),(22,0)],
          [(22,56),(44,56),(51,58),(55,62),(56,69),(55,76),(51,80),(44,81),(22,81)]],
    '3': [[(0,31),(20,31),(22,24),(26,20),(33,18),(41,19),(47,23),(49,30),
           (48,36),(44,40),(36,42),(25,42),(25,58),(35,58),(42,60),(46,65),
           (46,73),(42,80),(35,82),(28,81),(24,77),(22,71),(2,71),(4,82),
           (10,91),(19,97),(31,100),(43,100),(54,97),(62,91),(67,82),(68,72),
           (66,62),(61,55),(55,51),(63,47),(69,39),(71,28),(69,18),(63,9),
           (54,3),(43,0),(29,0),(17,3),(8,9),(3,17)]],
    'D': [[(0,0),(0,100),(36,100),(50,98),(61,93),(70,85),(76,74),(79,60),
           (79,40),(76,26),(70,15),(61,7),(50,2),(36,0)],
          [(22,19),(33,19),(43,21),(50,26),(55,35),(57,49),(55,65),(50,74),
           (43,79),(33,81),(22,81)]],
    'S': [[(0,32),(20,32),(22,25),(27,20),(36,18),(45,19),(51,23),(53,30),
           (51,35),(45,39),(21,46),(11,51),(5,58),(2,68),(3,78),(7,87),
           (14,94),(24,98),(35,100),(47,99),(58,95),(66,88),(70,79),(71,71),
           (51,71),(49,77),(44,81),(35,82),(27,81),(22,77),(21,71),(24,66),
           (31,63),(55,56),(65,50),(71,42),(73,31),(71,20),(66,11),(57,5),
           (47,1),(34,0),(22,1),(11,6),(4,14),(1,23)]],
    'K': [[(0,0),(0,100),(21,100),(21,58),(55,100),(81,100),(46,58),
           (83,0),(57,0),(32,42),(21,29),(21,0)]],
    '0': [[(0,50),(2,69),(6,82),(13,92),(23,98),(35,100),(47,98),(57,92),
           (64,82),(68,69),(70,50),(68,31),(64,18),(57,8),(47,2),(35,0),
           (23,2),(13,8),(6,18),(2,31)],
          [(21,50),(22,67),(25,76),(29,81),(35,82),(41,81),(45,76),(48,67),
           (49,50),(48,33),(45,24),(41,19),(35,18),(29,19),(25,24),(22,33)]],
}


def lettering():
    # Keep both halves of SK outside the centre latch and clear of the straps.
    for char, x, height in [('R',-1.656,.418), ('3',-1.290,.418), ('D',-.953,.418),
                            ('S',-.389,.355), ('K',.075,.355),
                            ('3',.557,.355), ('0',.850,.355)]:
        width = .89 if char=='K' else 1
        loops = [[Vector((x+(width*u+.17*v)*height*.01, 2.178+v*height*.01, 0))
                  for u,v in path] for path in LETTERS[char]]
        vertices = sum(loops, [])
        for tri in tessellate_polygon(loops):
            yield [(vertices[i].x, vertices[i].y) for i in tri]


def triquetta():
    # Three pointed arcs of the R3D badge, flattened for printing. Alternate
    # breaks on the crossing strands keep the weave legible in a single ink.
    x, y = .25, .25/3**.5
    radius = hypot(x,.45-y)
    ring = .382
    def strip(cx, cy, r, width, angle, steps):
        previous = None
        edges = []
        for edge in (r-width/2, r+width/2):
            # Intersect *each* radius with the tip bisector. Otherwise the
            # inside of the strip folds over near the three mitred corners.
            start = acos(-cx/edge) if cx else pi/3
            sweep = 2*(7*pi/6-start) if cx else 2*pi/3
            edges.append((edge,start,sweep))
        for i in range(steps+1):
            pair = []
            for edge,start,sweep in edges:
                t = start + sweep*i/steps
                u, v = cx+edge*cos(t), cy+edge*sin(t)
                pair.append((u,v))
            if previous:
                quad = previous + pair[::-1]
                # Clip both edges to the crossing arc, leaving a 7 mm reveal.
                if not cx:
                    pieces = under(quad,x,y,radius,.043)
                elif .26 < i/steps < .48:
                    pieces = under(quad,0,-2*y,radius,.043)
                elif i/steps > .78:
                    pieces = under(quad,0,0,ring,.029)
                else:
                    pieces = [quad]
                for piece in pieces:
                    if len(piece)>=3:
                        yield [(-2.924+u*cos(angle)-v*sin(angle), 2.391+u*sin(angle)+v*cos(angle))
                               for u,v in piece]
            previous = pair
    def under(quad, cx, cy, r, width):
        def distance(u,v):
            return hypot(u-cx,v-cy)-r
        gap = width/2+.007
        return clip(quad,-gap,False,distance), clip(quad,gap,True,distance)
    for i in range(3):
        yield from strip(x,y,radius,.043,i*tau/3,120)
        yield from strip(0,0,ring,.029,i*tau/3,100)


def clip(poly, limit, above, coordinate=lambda u,v:v):
    result = []
    for (x,y),(u,v) in zip(poly[-1:]+poly[:-1], poly):
        a,b = coordinate(x,y), coordinate(u,v)
        if (a < limit) != (b < limit):
            t = (limit-a)/(b-a)
            result.append((x+(u-x)*t, y+(v-y)*t))
        if (b >= limit) == above:
            result.append((u,v))
    return result


def print_face(g, sign, material, poly):
    # Match the five pressed profiles, down to the 4.5 mm chamfer at each
    # horizontal seam. The small offset prevents coplanar depth flicker.
    if sum(u*y-x*v for (u,v),(x,y) in zip(poly,poly[1:]+poly[:1])) < 0:
        poly = poly[::-1]
    lo, hi = min(y for _,y in poly), max(y for _,y in poly)
    for i in range(5):
        bottom = 1.685 + i*.27
        top = bottom+.27
        if lo >= top or hi <= bottom:
            continue
        for a,b in [(bottom,bottom+.0045),(bottom+.0045,top-.0045),(top-.0045,top)]:
            if lo >= b or hi <= a:
                continue
            cut = clip(clip(poly,a,True),b,False)
            if len(cut) >= 3:
                g.face(material, [(sign*(1.2355-max(0,.0045-min(y-bottom,top-y))), y, -sign*u)
                                  for u,y in cut])


def build(g):
    for sign, side in [(1,'Left'),(-1,'Right')]:
        g.part('print'+side)
        for artwork in (triquetta(), lettering()):
            for poly in artwork:
                print_face(g, sign, 'printInk', poly)
        # One continuous visual line starting below 30, masked by the ribs.
        start = .563
        for end in sorted([u for u in SIDE_RIBS if u > start]+[4.13]):
            stop = end-.038
            print_face(g, sign, 'printRed', [(start,2.025),(stop,2.025),(stop,2.079),(start,2.079)])
            start = end+.038
