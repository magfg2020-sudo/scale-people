"""Listing pictures. blender -b --factory-startup -P promo.py -- shot outdir"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mathutils import Vector
from scale_people import figure as F
from scale_people.poses import POSES
shot, out = sys.argv[sys.argv.index('--') + 1:][:2]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C = bpy.context; sc = C.scene
def mat(n, c, r=.8, a=1):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return m
WALL, DARK, GROUND = mat('w', (.80, .79, .76)), mat('d', (.10, .12, .14), .25), mat('g', (.56, .55, .53))
OR, WH, GR = (.90, .20, .03, 1), (.86, .86, .86, 1), (.05, .07, .09, 1)
def box(x0, x1, y0, y1, z0, z1, m=WALL):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = C.object; o.scale = (x1-x0, y1-y0, z1-z0); o.data.materials.append(m); return o
def one(x, y, z=0, yaw=0, **k): return F.add(C, location=(x, y, z), turn=math.radians(yaw), **k)
def cam(loc, at, lens=35, ortho=None):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = loc
    c.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens
    if ortho: c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
def sun(x, z, e):
    l = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); l.data.energy = e; l.data.angle = .03; l.rotation_euler = (math.radians(x), 0, math.radians(z)); sc.collection.objects.link(l)
def world(c, s):
    sc.world.use_nodes = True; b = sc.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = s
def house():
    box(-60, 60, -40, 60, -.2, 0, GROUND)
    for i in range(6): box(-7, 7, -.35 * (6 - i), 0, 0, .17 * (i + 1))          # stairs
    box(-9, 9, 0, 10, 0, 1.02)                                                     # plinth
    box(-8, 8, 5, 5.15, 1.02, 4.6, DARK)                                           # glass front
    for x in (-8, -4.8, -1.6, 1.6, 4.8, 8): box(x - .12, x + .12, 1.0, 1.24, 1.02, 4.6)
    for x in (-6.4, -3.2, 0, 3.2, 6.4): box(x - .04, x + .04, 4.9, 5.05, 1.02, 4.6)
    box(-9.4, 9.4, .4, 10, 4.6, 5.0); box(-5, 9, 3, 10, 5.0, 8.4); box(-3.8, 7.8, 2.95, 3.05, 5.9, 7.7, DARK); box(-5.5, 9.4, 2.4, 10, 8.4, 8.7)
    box(-9, -5.2, .6, .68, 5.0, 6.05); box(-9.0, -8.92, .6, 3, 5.0, 6.05)
sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.eevee.taa_render_samples = 64
try: sc.eevee.use_raytracing = True
except AttributeError: pass
def persons():
    one(-5.2, -4.6, 0, 60, kind='WOMAN', outfit='COAT', headwear='BUN', pose='WALK', color=OR)
    one(-6.4, -5.2, 0, 70, kind='CHILD', pose='WALK', color=OR)
    one(1.4, -.18, 1.02, -40, pose='RELAXED', color=OR); one(2.5, .1, 1.02, -100 + 200, kind='WOMAN', pose='TALK', color=OR)
    one(-2.6, -1.22, .51, 180, pose='WALK', color=OR, outfit='COAT', headwear='HAT')
    one(5.2, -3.6, 0, 170, pose='PHONE', color=OR); one(-6.9, 1.1, 5.0, 10, kind='WOMAN', pose='ARMS_CROSSED', color=OR)
    s = one(4.6, -.50, .51 , 0, kind='MAN', pose='SIT', color=OR); s.location.z = 1.02 - .44
if shot in ('hero', 'without', 'icon'):
    house(); sun(50, 48, 5.2); world((.50, .68, .92), .30); sc.view_settings.look = 'AgX - Medium High Contrast'
    if shot != 'without': persons()
    cam((-9.0, -15.5, 1.9), (-.5, 0, 2.75), 29)
    if shot == 'icon':
        for o in [o for o in sc.objects if o.type in ('MESH', 'CAMERA')]: bpy.data.objects.remove(o)
        box(-30, 30, -30, 30, -.2, 0, mat('i', (.93, .90, .84))); one(-.42, 0, 0, 25, pose='CONFIDENT', color=OR); one(.62, .1, 0, -20, kind='CHILD', pose='STAND', color=GR)
        cam((0, -8, 2.6), (.05, 0, .88), ortho=2.45); sc.render.resolution_x = sc.render.resolution_y = 256
elif shot == 'poses':
    box(-40, 40, -20, 40, -.2, 0, mat('p', (.88, .87, .84))); sun(48, -35, 4.2); world((.7, .8, .95), .32); sc.view_settings.look = 'AgX - Medium High Contrast'
    for i, p in enumerate(POSES):
        k = ('MAN', 'WOMAN')[i % 2]; o = one((i % 8) * 1.35, 0, 0, 38, kind=k, pose=p, color=OR if i % 3 == 0 else GR if i % 3 == 1 else WH, headwear='BUN' if k == 'WOMAN' else 'NONE')
        if p == 'SIT': box(i*1.35 - .25, i*1.35 + .25, -.05, .45, 0, .44)
    cam((4.72, -16, 3.4), (4.72, 0, .80), ortho=11.0)
elif shot == 'heights':
    box(-40, 40, -20, 40, -.2, 0, mat('p', (.88, .87, .84))); box(-40, 40, 1.5, 1.6, 0, 9, mat('q', (.88, .87, .84))); sun(48, -35, 4.0); world((.7, .8, .95), .32); sc.view_settings.look = 'AgX - Medium High Contrast'
    for z in range(0, 5): box(-4, 4, 1.44, 1.5, z * .5 - .006, z * .5 + .006, DARK)
    for x, k, h, hd in ((-3, 'MAN', 1.95, 'NONE'), (-1.8, 'MAN', 1.80, 'NONE'), (-.6, 'WOMAN', 1.80, 'BUN'), (.6, 'WOMAN', 1.68, 'NONE'), (1.8, 'CHILD', 1.40, 'NONE'), (3, 'CHILD', 1.10, 'NONE')): one(x, .9, 0, 10, kind=k, height=h, headwear=hd, color=OR if k == 'WOMAN' else GR if k == 'MAN' else WH)
    cam((0, -16, 1.12), (0, 0, 1.12), ortho=7.6)
sc.render.filepath = os.path.join(out, shot + '.png'); bpy.ops.render.render(write_still=True)
