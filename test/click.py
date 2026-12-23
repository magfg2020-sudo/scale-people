"""Real mouse clicks in a real window: blender --factory-startup --enable-event-simulate -p 50 50 1100 750 -P click.py -- outdir"""
import bpy, sys, traceback, os
out = sys.argv[sys.argv.index('--') + 1]; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scale_people; scale_people.register()
bpy.context.preferences.filepaths.temporary_directory = out  # keeps the owner's recovery file
log = open(os.path.join(out, 'click.txt'), 'w'); say = lambda *a: (print(*a, file=log), log.flush())
P = lambda: [o for o in bpy.data.objects if 'sp_kind' in o]
def run():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); r = next(r for r in a.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.mesh.primitive_plane_add(size=12); bpy.ops.mesh.primitive_cube_add(size=1, location=(2.5, 0, .5)); bpy.ops.ed.undo_push(message='scene')
    yield
    from bpy_extras.view3d_utils import location_3d_to_region_2d as L
    def at(p): q = L(r, a.spaces.active.region_3d, p); return int(r.x + q.x), int(r.y + q.y)
    def click(x, y, b='LEFTMOUSE'):
        w.event_simulate('MOUSEMOVE', 'NOTHING', x=x, y=y); yield
        w.event_simulate(b, 'PRESS', x=x, y=y); yield
        w.event_simulate(b, 'RELEASE', x=x, y=y); yield; yield
    w.event_simulate('MOUSEMOVE', 'NOTHING', x=at((0, -2, 0))[0], y=at((0, -2, 0))[1]); yield
    with bpy.context.temp_override(window=w, area=a, region=r): say(bpy.ops.scale_people.place('INVOKE_DEFAULT'))
    yield
    for p in ((-2, -2, 0), (2.5, 0, 1.0), (0, -3, 0)): yield from click(*at(p)); say('clicked', p, [tuple(round(c, 2) for c in o.location) for o in P()])
    assert len(P()) == 3 and any(abs(o.location.z - 1) < .02 for o in P())
    w.event_simulate('Z', 'PRESS', ctrl=True, x=at((0, 0, 0))[0], y=at((0, 0, 0))[1]); yield; yield
    say('after undo', len(P())); assert len(P()) == 2
    yield from click(*at((-3.5, 1, 0))); say('again', len(P())); assert len(P()) == 3
    with bpy.context.temp_override(window=w, area=a): bpy.ops.screen.screenshot(filepath=os.path.join(out, 'click.png'))
    yield from click(*at((1, -4, 0)), 'RIGHTMOUSE')
    yield from click(*at((1, -4, 0))); say('after stop', len(P())); assert len(P()) == 3
    say('ALL OK')
g = run()
def tick():
    try: next(g); return .25
    except StopIteration: pass
    except Exception: say(traceback.format_exc())
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=1.5)
