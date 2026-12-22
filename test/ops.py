"""Presses every button. blender -b --factory-startup -P ops.py -- file.zip"""
import bpy, sys, math
from mathutils import Vector
z = sys.argv[sys.argv.index('--') + 1]
bpy.ops.extensions.package_install_files(filepath=z, repo='user_default', enable_on_install=True, overwrite=True)
C = bpy.context; sc = C.scene; s = sc.scale_people
for o in list(sc.objects): bpy.data.objects.remove(o)
def box(o):
    C.view_layer.update(); v = [o.matrix_world @ x.co for x in o.data.vertices]
    return min(p.z for p in v), max(p.z for p in v)
for k, h in (('MAN', 1.80), ('WOMAN', 1.68), ('CHILD', 1.22)):
    s.kind = k; assert abs(s.height - h) < 1e-5
    s.pose = 'STAND'; bpy.ops.scale_people.add(); lo, hi = box(C.object); print(k, round(lo, 3), round(hi, 3)); assert abs(lo) < .001 and abs(hi - h) < .005, (k, lo, hi)
s.kind = 'MAN'; s.height = 1.95; bpy.ops.scale_people.change(); lo, hi = box(C.object); print('1.95 m ->', round(hi, 3)); assert abs(hi - 1.95) < .005 and C.object['sp_kind'] == 'MAN'
tops = {}
for p in s.bl_rna.properties['pose'].enum_items.keys():
    s.pose = p; s.outfit = 'COAT'; s.headwear = 'HAT'; bpy.ops.scale_people.change(); lo, hi = box(C.object); tops[p] = round(hi, 2); assert abs(lo) < .001
    up = C.object.data; assert len(up.polygons) > 1000 and not C.object.modifiers
print('poses', tops)
bpy.ops.mesh.primitive_cube_add(size=1, location=(8, 0, .5)); step = C.object
sc.cursor.location = (8, 0, 3); bpy.ops.scale_people.add(); ob = C.object; bpy.ops.scale_people.drop(); C.view_layer.update(); print('dropped to', round(ob.location.z, 3)); assert abs(ob.location.z - 1) < .001
bpy.ops.object.parent_set  # noqa
bpy.ops.object.duplicate(); ob.location.z = 5; C.view_layer.update(); bpy.ops.scale_people.drop(); assert abs(C.object.location.z - 1) < .001
s.vary = True; n = len(sc.objects)
for i in range(25): bpy.ops.scale_people.add()
assert len(sc.objects) == n + 25; assert len({o.data.name for o in sc.objects if 'sp_kind' in o}) > 8
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.scale_people.add(); assert C.mode == 'OBJECT'
lc = C.view_layer.layer_collection.children['Scale People']; lc.exclude = True; s.vary = False; s.pose = 'TALK'; s.kind = 'WOMAN'; bpy.ops.scale_people.add(); lc.exclude = False
junk = [x.name for d in (bpy.data.objects, bpy.data.meshes, bpy.data.armatures) for x in d if x.name.startswith('SP_tmp')]; assert not junk, junk
bpy.ops.preferences.addon_disable(module='bl_ext.user_default.scale_people')
print('ALL OK', bpy.app.version_string)
