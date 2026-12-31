"""Create the visual and functional geometry together in Blender, Y up, Z forward."""
from pathlib import Path
import sys
import math
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry import Geometry, COLORS
from mechanics import CATCH, COLLISIONS, EYE, RAM, STAGES, PINS, SEAT
import box_body
import chassis
import rear
import side_print
COLORS.update(panel=(.84,.816,.748), frame=(.043,.051,.062), reflector=(.75,.008,.006),
              cabDark=(.005,.006,.008), cabAmberCup=(.49,.082,.002),
              opticChrome=(.52,.56,.58), opticGlass=(.76,.85,.89,.20),
              rubyShade=(.21,.003,.006), rubyGlass=(.64,.006,.008,.38), amberGlass=(1,.32,.004,.37),
              litTurnLeft=(1,.36,.008), litTurnRight=(1,.36,.008))


def hydraulics(g):
    # Four corner ball seats support the two possible longitudinal pivots
    # and the aft cross-axis. The selected side remains seated during lift.
    for z in (PINS['Rear'][2], 2.65):
        for s in (-1, 1):
            g.part('Chassis')
            g.box('frame',(s*.802,1.306,z),(.808,.093,.106),.012)
            g.rod('frame',(s*.484,1.248,z),(s*1.14,1.302,z),.039,8)
            g.rod('frame',(s*1.17,1.327,z),(s*1.17,SEAT-.042,z),.064,20)
            # Turned seat and spherical head; the ball lifts out with the deck.
            g.rod('steel',(s*1.17,SEAT-.051,z),(s*1.17,SEAT-.039,z),.046,20)
            g.part('Bed')
            g.rod('frame',(s*1.17,SEAT+.022,z),(s*1.17,1.544,z),.031,20)
            for i in range(11):
                lat=math.pi*(i/10-.5)
                ring=[(s*1.17+.039*math.cos(lat)*math.cos(j*math.tau/16),
                       SEAT+.039*math.sin(lat),z+.039*math.cos(lat)*math.sin(j*math.tau/16))
                      for j in range(16)]
                if i:
                    for k in range(16):
                        g.face('steel',(prev[k-1],ring[k-1],ring[k],prev[k]))
                prev=ring
    g.part('Bed')
    g.box('frame', (0, 1.602, -.45), (.70, .036, .273), .008)
    for sign in (-1, 1):
        g.box('frame', (sign*.092, 1.55, -.45), (.042, .136, .175), .018)
    g.part('Chassis')
    for s in (-1,1):
        g.rod('steel', (s*.119,.55,-.45), (s*.274,.55,-.45), .048, 20)
    g.part('Ram')
    g.rod('frame',(0,-.048,0),(0,.80,0),.142,40)
    for y in (.02,.74,.80):
        g.rod('frame',(0,y-.025,0),(0,y+.016,0),.156,40)
    for i in range(1,STAGES+1):
        g.part('Tube'+str(i))
        r = .135-.021*i
        top = .81+i*.029
        g.rod('silver',(0,.047,0),(0,top,0),r,36)
        g.rod('steel',(0,top-.014,0),(0,top,0),r+.011,36)
    y = EYE[1]-RAM[1]
    g.rod('steel',(0,.92,0),(0,y,0),.046,20)
    g.rod('steel',(-.064,y,0),(.064,y,0),.055,24)
    g.rod('silver',(-.126,y,0),(.126,y,0),.027,16)


def latches(g):
    # Hook fingers sit just outside the bottom hinge pins. Each bank opens
    # independently, rotating down and out before the selected wall moves.
    for side, (x, y, z) in CATCH.items():
        lateral = side != 'Rear'
        ribs = box_body.SIDE_RIBS if lateral else box_body.END_RIBS
        def local(u, h, d):
            if lateral:
                return (math.copysign(abs(x)+d, x), y+h, u)
            return (u, y+h, z-d)
        g.part('lock'+side)
        length = max(ribs)+.097
        g.rod('steel',local(-length,0,0),local(length,0,0),.009,10)
        for u in ribs:
            g.part('Bed')
            for offset in (-.066,.066):
                g.rod('panel',local(u+offset-.012,0,0),local(u+offset+.012,0,0),.019,12)
            g.part('lock'+side)
            for a,b in [((0,0),(.040,.024)),((.040,.024),(.087,.030)),((.087,.030),(.097,.027))]:
                g.rod('panel',local(u,*a),local(u,*b),.010,8)


def lamps(g):
    # The same R3D castings, prismatic lenses and reflectors as the tractor.
    light = Geometry()
    rear.build(light)
    rear.sources(light, 1, 'Left')
    rear.sources(light, -1, 'Right')
    for ((_, name), mat), tris in light.parts.items():
        g.part(name)
        for a,b,c,n in tris:
            if max(a.y,b.y,c.y) < .70:  # truck's separate plate carrier
                continue
            shift=Vector((-.040 if a.x>0 else .040,.034,-2.39))
            g.parts[g.current,mat].append((a+shift,b+shift,c+shift,n))
    g.part('Heckleuchten')
    for s in (-1,1):
        for size, depth, key in [(.090, -3.796, 'silver'),(.079, -3.798, 'reflector')]:
            x = s*1.067
            g.face(key,[(x-size,.629,depth),(x+size,.629,depth),(x,.629-1.6*size,depth)])
        g.box('black',(s*.177,.755,-4.054),(.078,.023,.042),.005)
        g.box('opticGlass',(s*.177,.742,-4.057),(.064,.005,.028),.002)


def visual(g):
    chassis.build(g)
    box_body.build(g)
    box_body.build_extension(g)
    latches(g)
    hydraulics(g)
    lamps(g)
    COLORS.update(side_print.INK)
    side_print.build(g)
