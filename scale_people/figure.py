# SPDX-License-Identifier: GPL-3.0-or-later
"""Makes posed people as plain, light meshes that share their data."""
import bpy
from mathutils import Vector
from .body import KINDS, body_mesh
from .poses import POSES, local_rotations, rotations

COLLECTION = "Scale People"
MATERIAL = "Scale People"
# Measured height of each unscaled body, standing, without a hat.
STATURE = {"MAN": 1.7461, "WOMAN": 1.7531, "CHILD": 1.8256}


def material():
    """Matte, coloured by the object colour, so one material serves everybody."""
    mat = bpy.data.materials.get(MATERIAL)
    if mat:
        return mat
    mat = bpy.data.materials.new(MATERIAL)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    sh = nt.nodes.new("ShaderNodeBsdfPrincipled")
    info.location, sh.location, out.location = (-300, 0), (-100, 0), (200, 0)
    sh.inputs["Roughness"].default_value = 0.75
    nt.links.new(info.outputs["Color"], sh.inputs["Base Color"])
    nt.links.new(sh.outputs[0], out.inputs["Surface"])
    return mat


def collection(scene):
    c = bpy.data.collections.get(COLLECTION) or bpy.data.collections.new(COLLECTION)
    if c.name not in scene.collection.children:
        scene.collection.children.link(c)
    return c


def _posed(context, mesh, groups, bones, pose):
    """The body bent into a pose, with its lowest point at height 0."""
    view, root = context.view_layer, context.scene.collection
    active, picked = view.objects.active, [o for o in view.objects if o.select_get()]
    arm = bpy.data.armatures.new("SP_tmp")
    rig = bpy.data.objects.new("SP_tmp", arm)
    body = bpy.data.objects.new("SP_tmp", mesh)
    try:
        root.objects.link(rig)
        root.objects.link(body)
        view.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for n, (a, b, parent, _) in bones.items():
            e = arm.edit_bones.new(n)
            e.head, e.tail = a, b
            if parent:
                e.parent = arm.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        for g in groups:
            body.vertex_groups.new(name=g)
        m = body.modifiers.new("Armature", "ARMATURE")
        m.object = rig
        m.use_deform_preserve_volume = True
        rest = {b.name: b.matrix_local.to_3x3() for b in arm.bones}
        for n, r in local_rotations(rotations(POSES[pose], bones), bones, rest).items():
            rig.pose.bones[n].rotation_mode = "QUATERNION"
            rig.pose.bones[n].rotation_quaternion = r
        view.update()
        me = bpy.data.meshes.new_from_object(body.evaluated_get(context.evaluated_depsgraph_get()))
    finally:
        bpy.data.objects.remove(body)
        bpy.data.objects.remove(rig)
        bpy.data.armatures.remove(arm)
        view.update()
        view.objects.active = active
        for o in view.objects:
            o.select_set(o in picked)
    low = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        v.co.z -= low
    return me


def person_mesh(context, kind, outfit, headwear, pose):
    """Shared by everybody who looks the same."""
    key = f"ScalePerson_{pose}_{kind}_{outfit}_{headwear}"
    me = bpy.data.meshes.get(key)
    if not me:
        me = _posed(context, *body_mesh(kind, outfit, headwear, "MEDIUM"), pose)
        me.name = key
    return me


def _wear(ob, kind, outfit, headwear, pose, height, color):
    if not ob.data.materials:
        ob.data.materials.append(material())
    ob.scale = (height / STATURE[kind],) * 3
    ob.color = color
    ob["sp_kind"], ob["sp_outfit"], ob["sp_headwear"], ob["sp_detail"], ob["sp_pose"] = kind, outfit, headwear, "MEDIUM", pose


def add(context, kind="MAN", outfit="SUIT", headwear="NONE", pose="STAND", height=None, color=(0.8, 0.8, 0.8, 1), location=(0, 0, 0), turn=0.0):
    height = height or KINDS[kind]["height"]
    ob = bpy.data.objects.new(f"Person {height:.2f} m", person_mesh(context, kind, outfit, headwear, pose))
    collection(context.scene).objects.link(ob)
    _wear(ob, kind, outfit, headwear, pose, height, color)
    ob.location = location
    ob.rotation_euler.z = turn
    return ob


def change(context, ob, kind, outfit, headwear, pose, height, color):
    """Same place and direction, another person."""
    ob.data = person_mesh(context, kind, outfit, headwear, pose)
    _wear(ob, kind, outfit, headwear, pose, height, color)
    ob.name = f"Person {height:.2f} m"


def ray(context, origin, direction):
    """First thing hit that isn't one of our people: (point, normal), or None."""
    deps = context.evaluated_depsgraph_get()
    origin, direction = Vector(origin), Vector(direction).normalized()
    for _ in range(100):
        hit, point, normal, _, ob, _ = context.scene.ray_cast(deps, origin, direction)
        if not hit:
            return None
        if "sp_kind" not in ob:
            return point, normal
        origin = point + direction * 0.001
    return None
