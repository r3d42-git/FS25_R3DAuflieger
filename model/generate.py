"""Generate an editable SK 30 study from the authored meshes, without game assets."""
import sys
from pathlib import Path
import bpy
from mathutils import Matrix

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Start Blender in background mode without a project file")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import Geometry, COLORS, visual
from mechanics import RAM, TOP, CATCH, PIVOTS

out = HERE.parent / "build" / "R3D-SK30.blend"
out.parent.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
g = Geometry()
visual(g)
origin = {**PIVOTS, **{"lock"+key: pos for key, pos in CATCH.items()}}
axes = Matrix.Rotation(1.5707963267948966, 4, 'X')
collections = {}
for ((_, part), key), tris in g.parts.items():
    if part not in collections:
        group = bpy.data.collections.new(part)
        scene.collection.children.link(group)
        collections[part] = group
        if part in TOP:
            group.hide_viewport = group.hide_render = True
    name = part + '_' + key
    mesh = bpy.data.meshes.new(name)
    xyz = [p for a,b,c,_ in tris for p in (a,b,c)]
    mesh.from_pydata(xyz, [], [(i,i+1,i+2) for i in range(0,len(xyz),3)])
    paint = bpy.data.materials.get(key)
    if paint is None:
        paint = bpy.data.materials.new(key)
        color = COLORS[key]
        paint.diffuse_color = (*color, 1) if len(color)==3 else color
        paint.metallic = .72 if key in ('steel', 'silver') else .09
        paint.roughness = .33
    mesh.materials.append(paint)
    obj = bpy.data.objects.new(name,mesh)
    collections[part].objects.link(obj)
    # The hydraulic stages have local coordinates. Other meshes are in frame space.
    anchor = origin.get(part, (0,0,0))
    if part == 'Ram' or part.startswith('Tube'):
        anchor = RAM
    elif part in origin:
        mesh.transform(Matrix.Translation(anchor).inverted())
    obj.matrix_world = axes @ Matrix.Translation(anchor)

assert {*TOP, *PIVOTS, 'Chassis', 'Feet', 'Ram'} <= collections.keys()
print("SK 30:", len(collections), "collections,", len(scene.objects), "meshes")
bpy.ops.wm.save_as_mainfile(filepath=str(out))
