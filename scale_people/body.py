# SPDX-License-Identifier: GPL-3.0-or-later
"""Builds the body: a closed mesh in a relaxed A-pose, a small armature, and skin weights."""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector

# Proportions of a 1.75 m adult. Figures look towards -Y; their left side is +X.
KINDS = {
    "MAN": dict(height=1.80, shoulder=0.190, chest=(0.168, 0.112), waist=(0.138, 0.098), hip=(0.150, 0.108), limb=1.0, head=1.0),
    "WOMAN": dict(height=1.68, shoulder=0.162, chest=(0.142, 0.106), waist=(0.112, 0.086), hip=(0.166, 0.114), limb=0.88, head=1.03),
    "HEAVY": dict(height=1.76, shoulder=0.200, chest=(0.196, 0.142), waist=(0.200, 0.165), hip=(0.188, 0.142), limb=1.18, head=1.02),
    "CHILD": dict(height=1.22, shoulder=0.158, chest=(0.138, 0.104), waist=(0.126, 0.098), hip=(0.134, 0.100), limb=0.96, head=1.38),
}
VERSION = 1
ARM_ANGLE = math.radians(32)


def joints(k):
    """Joint positions for a kind, before scaling to its height."""
    s = k["shoulder"]
    j = {"hips": Vector((0, 0, 0.93)), "spine": Vector((0, 0, 1.03)), "chest": Vector((0, 0, 1.20)), "neck": Vector((0, 0.008, 1.455)),
         "head": Vector((0, -0.005, 1.545)), "top": Vector((0, -0.012, 1.75))}
    for side, x in (("L", 1), ("R", -1)):
        d = Vector((x * math.sin(ARM_ANGLE), 0, -math.cos(ARM_ANGLE)))
        sh = Vector((x * s, 0.005, 1.405))
        j["shoulder." + side] = sh
        j["elbow." + side] = sh + d * 0.285
        j["wrist." + side] = sh + d * 0.535
        j["tip." + side] = sh + d * 0.715
        j["hip." + side] = Vector((x * 0.088, 0, 0.915))
        j["knee." + side] = Vector((x * 0.100, -0.006, 0.500))
        j["ankle." + side] = Vector((x * 0.108, 0.012, 0.085))
        j["toe." + side] = Vector((x * 0.125, -0.165, 0.028))
    return j


def bone_table(j):
    """name -> (head, tail, parent, skin radius)"""
    t = {"hips": (j["hips"], j["spine"], None, 0.14), "spine": (j["spine"], j["chest"], "hips", 0.13), "chest": (j["chest"], j["neck"], "spine", 0.15),
         "neck": (j["neck"], j["head"], "chest", 0.055), "head": (j["head"], j["top"], "neck", 0.095)}
    for s in ("L", "R"):
        t["upper_arm." + s] = (j["shoulder." + s], j["elbow." + s], "chest", 0.050)
        t["forearm." + s] = (j["elbow." + s], j["wrist." + s], "upper_arm." + s, 0.040)
        t["hand." + s] = (j["wrist." + s], j["tip." + s], "forearm." + s, 0.035)
        t["thigh." + s] = (j["hip." + s], j["knee." + s], "hips", 0.080)
        t["shin." + s] = (j["knee." + s], j["ankle." + s], "thigh." + s, 0.055)
        t["foot." + s] = (j["ankle." + s], j["toe." + s], "shin." + s, 0.045)
    return t


def _loft(bm, rings, seg=28):
    """rings: [(centre, x axis, y axis)] from one end to the other. Closed at both ends."""
    loops = []
    for c, ax, ay in rings:
        loops.append([bm.verts.new(c + ax * math.cos(a) + ay * math.sin(a)) for a in (2 * math.pi * i / seg for i in range(seg))])
    for a, b in zip(loops, loops[1:]):
        for i in range(seg):
            n = (i + 1) % seg
            bm.faces.new((a[i], a[n], b[n], b[i]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])


def _limb(bm, points, flat=1.0, side=None):
    """points: [(position, radius)]. A round tube with soft ends; flat < 1 squeezes it along `side`."""
    first, last = Vector(points[0][0]), Vector(points[-1][0])
    axis = (last - first).normalized()
    ref = Vector(side) if side else (Vector((0, 1, 0)) if abs(axis.y) < 0.8 else Vector((0, 0, 1)))
    ax = (ref - axis * ref.dot(axis)).normalized()
    ay = axis.cross(ax)
    r0, r1 = points[0][1], points[-1][1]
    rings = [(first - axis * r0 * math.cos(t), r0 * math.sin(t)) for t in (0.25, 0.65, 1.1)]
    rings += [(Vector(p), r) for p, r in points]
    rings += [(last + axis * r1 * math.cos(t), r1 * math.sin(t)) for t in (1.1, 0.65, 0.25)]
    _loft(bm, [(c, ax * r * flat, ay * r) for c, r in rings], 20)


def _oval(bm, centre, size):
    m = Matrix.Translation(centre) @ Matrix.Diagonal((*size, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1, matrix=m)


def _flat_rings(rows):
    return [(Vector((0, y, z)), Vector((rx, 0, 0)), Vector((0, ry, 0))) for z, y, rx, ry in rows]


def _raw(k, j, outfit):
    bm = bmesh.new()
    (cx, cy), (wx, wy), (hx, hy) = k["chest"], k["waist"], k["hip"]
    s, m = k["shoulder"], k["limb"]
    _loft(bm, _flat_rings([(0.835, 0.004, hx * 0.62, hy * 0.72), (0.875, 0.006, hx * 0.92, hy * 0.95), (0.935, 0.006, hx, hy), (1.01, 0.002, (hx + wx) / 2, (hy + wy) / 2),
                           (1.09, -0.002, wx, wy), (1.18, -0.004, (wx + cx) / 2 * 1.01, (wy + cy) / 2), (1.28, -0.006, cx, cy), (1.36, -0.002, max(cx, s * 0.92), cy * 0.90),
                           (1.415, 0.004, s * 0.80, cy * 0.66), (1.450, 0.008, s * 0.46, cy * 0.52), (1.475, 0.010, 0.056, 0.056)]))
    if k is KINDS["WOMAN"]:
        for x in (-1, 1):
            _oval(bm, Vector((x * 0.062, -0.074, 1.285)), (0.060, 0.050, 0.058))
    n = 0.050 * (0.9 + 0.1 * m)
    _limb(bm, [(j["neck"] - Vector((0, 0, 0.03)), n * 1.12), (j["head"] + Vector((0, 0, 0.02)), n * 0.96)])
    h = k["head"]
    base = j["head"]
    _oval(bm, base + Vector((0, 0.000, 0.108)) * h, (0.076 * h, 0.094 * h, 0.098 * h))
    _oval(bm, base + Vector((0, -0.026, 0.040)) * h, (0.056 * h, 0.066 * h, 0.066 * h))
    for side in ("L", "R"):
        g = lambda n_: j[f"{n_}.{side}"]
        sh, el, wr, tip = g("shoulder"), g("elbow"), g("wrist"), g("tip")
        inner = Vector((sh.x * 0.62, sh.y, sh.z + 0.012))
        _limb(bm, [(inner, 0.050 * m), (sh, 0.057 * m), (sh.lerp(el, 0.30), 0.054 * m), (el, 0.040 * m), (el.lerp(wr, 0.28), 0.042 * m), (wr, 0.027 * m)])
        d = (tip - wr).normalized()
        _limb(bm, [(wr, 0.026 * m), (wr + d * 0.055, 0.041), (wr + d * 0.105, 0.036), (tip - d * 0.022, 0.022)], flat=0.52, side=(1, 0, 0))
        _limb(bm, [(wr + d * 0.03 + Vector((0, -0.020, 0)), 0.014), (wr + d * 0.085 + Vector((0, -0.052, 0)), 0.013)])
        hp, kn, an, toe = g("hip"), g("knee"), g("ankle"), g("toe")
        _limb(bm, [(hp + Vector((0, 0.006, 0.005)), 0.090 * m), (hp.lerp(kn, 0.35), 0.081 * m), (kn, 0.055 * m), (kn.lerp(an, 0.28) + Vector((0, 0.014, 0)), 0.056 * m), (kn.lerp(an, 0.7), 0.040 * m), (an, 0.034 * m)])
        heel = Vector((an.x, an.y + 0.030, 0.040))
        _limb(bm, [(heel, 0.036), (heel.lerp(toe, 0.45) + Vector((0, 0, 0.010)), 0.043), (Vector((toe.x, toe.y + 0.02, 0.030)), 0.034)], side=(0, 0, 1), flat=0.92)
        _limb(bm, [(an + Vector((0, 0, 0.01)), 0.036 * m), (heel, 0.036)])
    if outfit in ("COAT", "ROBE"):
        end = 0.46 if outfit == "COAT" else 0.035
        flare = 0.060 if outfit == "COAT" else 0.115
        g = 0.014
        rows = [(1.40, 0.002, max(cx, s * 0.90) + g * 0.5, cy * 0.80 + g), (1.30, -0.005, cx + g, cy + g), (1.18, -0.004, (wx + cx) / 2 + g, (wy + cy) / 2 + g), (1.09, -0.001, wx + g, wy + g)]
        for i in range(1, 10):
            t = i / 9
            grow = flare * t ** 1.2
            into = _smooth(0, 0.28, t)
            rows.append((1.09 + (end - 1.09) * t, 0.004, wx + (max(wx, hx) - wx) * into + g + grow, wy + (max(wy, hy) - wy) * into + g + grow * 0.9))
        _loft(bm, _flat_rings(list(reversed(rows))))
    return bm


def _extras(bm, k, j, headwear):
    """Thin parts, added after the body has been fused."""
    h = k["head"]
    top = j["head"] + Vector((0, 0, 0.108)) * h
    if headwear == "HAT":
        for z, r, t in ((0.022, 0.158, 0.012), (0.070, 0.099, 0.096)):
            _loft(bm, [(top + Vector((0, 0, z - t / 2)) * h, Vector((r * h, 0, 0)), Vector((0, r * 1.12 * h, 0))), (top + Vector((0, 0, z + t / 2)) * h, Vector((r * 0.93 * h, 0, 0)), Vector((0, r * 1.05 * h, 0)))])
    elif headwear == "BUN":
        _oval(bm, top + Vector((0, 0.088, 0.048)) * h, (0.044 * h,) * 3)
        _oval(bm, top + Vector((0, 0.012, 0.010)) * h, (0.084 * h, 0.099 * h, 0.099 * h))
    elif headwear == "LONG_HAIR":
        _oval(bm, top + Vector((0, 0.012, 0.008)) * h, (0.087 * h, 0.100 * h, 0.101 * h))
        _loft(bm, [(top + Vector((0, y, z)) * h, Vector((rx * h, 0, 0)), Vector((0, ry * h, 0))) for z, y, rx, ry in ((0.02, 0.018, 0.086, 0.090), (-0.09, 0.040, 0.094, 0.070), (-0.19, 0.056, 0.092, 0.050), (-0.25, 0.062, 0.070, 0.032))])


def _segment_distance(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def _smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def _weights(p, bones, outfit):
    d = {n: _segment_distance(p, a, b) / r for n, (a, b, _, r) in bones.items()}
    skirt = outfit != "SUIT" and p.z < 1.0 and abs(p.x) < 0.36
    if skirt:
        near = min(d[n] for n in d if n.split(".")[0] in ("thigh", "shin", "foot"))
        arm = min(d[n] for n in d if n.split(".")[0] in ("forearm", "hand", "upper_arm"))
        if arm > 1.5 and (outfit == "ROBE" or near > 1.25 or p.z > 0.60):
            left = _smooth(-0.13, 0.13, p.x)
            up = _smooth(0.80, 1.00, p.z)
            low = 1 - _smooth(0.40, 0.62, p.z)
            w = {"hips": up}
            for s, share in (("L", left), ("R", 1 - left)):
                w["thigh." + s] = (1 - up) * share * (1 - low)
                w["shin." + s] = (1 - up) * share * low
            return {n: v for n, v in w.items() if v > 0.01}
    m = min(d.values())
    w = {n: math.exp(-7.0 * (v - m)) for n, v in d.items()}
    best = sorted(w.items(), key=lambda x: -x[1])[:4]
    total = sum(v for _, v in best)
    return {n: v / total for n, v in best if v / total > 0.02}


_DETAIL = {"LOW": (0.024, 700), "MEDIUM": (0.018, 2200), "HIGH": (0.012, 7000)}


def body_mesh(kind, outfit, headwear, detail):
    """Returns (mesh with weights in its vertex groups order, group names, bones). The mesh is cached in the file."""
    k = KINDS[kind]
    j = joints(k)
    bones = bone_table(j)
    names = list(bones)
    key = f"SP_body_{kind}_{outfit}_{headwear}_{detail}"
    old = bpy.data.meshes.get(key)
    if old and old.get("sp_version") == VERSION:
        return old, names, bones
    voxel, faces = _DETAIL[detail]
    bm = _raw(k, j, outfit)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    raw = bpy.data.meshes.new("SP_tmp")
    bm.to_mesh(raw)
    bm.free()
    ob = bpy.data.objects.new("SP_tmp", raw)
    bpy.context.scene.collection.objects.link(ob)
    r = ob.modifiers.new("r", "REMESH")
    r.mode = "VOXEL"
    r.voxel_size = voxel
    s = ob.modifiers.new("s", "SMOOTH")
    s.factor = 0.5
    s.iterations = max(2, round(0.10 / voxel))
    bpy.context.view_layer.update()
    n = len(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
    if n * 2 > faces:
        dec = ob.modifiers.new("d", "DECIMATE")
        dec.ratio = faces / (n * 2)
        bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(raw)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    body_count = len(bm.verts)
    _extras(bm, k, j, headwear)
    bm.verts.ensure_lookup_table()
    layer = bm.verts.layers.deform.verify()
    for i, v in enumerate(bm.verts):
        w = {"head": 1.0} if i >= body_count else _weights(v.co, bones, outfit)
        for n_, x in w.items():
            v[layer][names.index(n_)] = x
    extra = [f for f in bm.faces if all(v.index >= body_count for v in f.verts)] if len(bm.verts) > body_count else []
    if extra:
        bmesh.ops.recalc_face_normals(bm, faces=extra)
    bm.to_mesh(mesh)
    bm.free()
    mesh.name = key
    mesh["sp_version"] = VERSION
    for p in mesh.polygons:
        p.use_smooth = detail != "LOW"
    return mesh, names, bones
