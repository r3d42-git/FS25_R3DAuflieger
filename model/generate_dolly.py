"""Generate an editable TD 20 study from the authored meshes, without game assets."""
import sys
from math import pi
from pathlib import Path

import bpy
from mathutils import Matrix

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Start Blender in background mode without a project file")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from dolly_chassis import SADDLE, build
from dolly_drawbar import LEG_Z
from model import COLORS, Geometry

out = HERE.parent / "build" / "R3D-TD20.blend"
out.parent.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

geo = Geometry()
build(geo)
colors = {**COLORS, 'panel': COLORS['frame']}
axes = Matrix.Rotation(pi / 2, 4, 'X')
origins = {'Saddle': SADDLE, 'Feet': (0, 0, LEG_Z)}
collections = {}

for ((_, part), key), triangles in geo.parts.items():
    if part not in collections:
        collection = bpy.data.collections.new(part)
        scene.collection.children.link(collection)
        collections[part] = collection

    name = f'{part}_{key}'
    mesh = bpy.data.meshes.new(name)
    vertices = {}
    faces = []
    for a, b, c, _ in triangles:
        faces.append(tuple(vertices.setdefault(tuple(point), len(vertices)) for point in (a, b, c)))
    mesh.from_pydata(list(vertices), [], faces)

    paint = bpy.data.materials.get(key)
    if paint is None:
        paint = bpy.data.materials.new(key)
        color = colors[key]
        paint.diffuse_color = (*color, 1) if len(color) == 3 else color
        paint.metallic = .72 if key in ('steel', 'silver') else .09
        paint.roughness = .33
    mesh.materials.append(paint)

    obj = bpy.data.objects.new(name, mesh)
    collections[part].objects.link(obj)
    origin = Matrix.Translation(origins.get(part, (0, 0, 0)))
    mesh.transform(origin.inverted())
    obj.matrix_world = axes @ origin

assert {'Chassis', 'Feet', 'Saddle', 'Heckleuchten'} <= collections.keys()
print("TD 20:", len(collections), "collections,", len(scene.objects), "meshes")
bpy.ops.wm.save_as_mainfile(filepath=str(out))
