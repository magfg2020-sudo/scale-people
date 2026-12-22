# SPDX-License-Identifier: GPL-3.0-or-later
"""Scale People: true-to-size people for buildings, rooms, products and sets."""
import math
import random
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, PointerProperty
from bpy_extras import view3d_utils
from mathutils import Vector
from . import figure as F
from .body import KINDS
from .poses import POSES

KIND = [("MAN", "Man", ""), ("WOMAN", "Woman", ""), ("CHILD", "Child", "")]
OUTFIT = [("SUIT", "None", "Plain body"), ("COAT", "Coat or dress", "Knee-length")]
HEAD = [("NONE", "None", ""), ("HAT", "Hat", ""), ("BUN", "Hair bun", "")]
POSE = [(k, v["label"], "") for k, v in POSES.items()]
UPRIGHT = [k for k in POSES if k != "SIT"]


def _own_height(self, _context):
    self.height = KINDS[self.kind]["height"]


class SCALEPEOPLE_settings(bpy.types.PropertyGroup):
    kind: EnumProperty(name="Body", items=KIND, update=_own_height)
    height: FloatProperty(name="Height", default=1.80, min=0.5, max=2.5, unit="LENGTH", description="Standing height. Changes with the body; set your own after it")
    pose: EnumProperty(name="Pose", items=POSE)
    outfit: EnumProperty(name="Clothes", items=OUTFIT)
    headwear: EnumProperty(name="Head", items=HEAD)
    color: FloatVectorProperty(name="Colour", subtype="COLOR", size=4, min=0, max=1, default=(0.8, 0.8, 0.8, 1))
    vary: BoolProperty(name="Different people", default=False, description="Each new person gets a random body, pose and clothes. The colour stays")
    turn: BoolProperty(name="Random direction", default=True, description="Off: new people look towards you, or along -Y from the button")


def people(context):
    return [o for o in context.selected_objects if o.type == "MESH" and "sp_kind" in o]


def _one(context, location, turn):
    s = context.scene.scale_people
    if s.vary:
        kind = random.choices(("MAN", "WOMAN", "CHILD"), (5, 5, 1))[0]
        head = {"MAN": ("NONE", "NONE", "HAT"), "WOMAN": ("NONE", "BUN"), "CHILD": ("NONE",)}[kind]
        look = dict(kind=kind, outfit=random.choice(("SUIT", "COAT")) if kind != "CHILD" else "SUIT", headwear=random.choice(head), pose=random.choice(UPRIGHT))
    else:
        look = dict(kind=s.kind, outfit=s.outfit, headwear=s.headwear, pose=s.pose, height=s.height)
    if s.turn:
        turn = random.uniform(-math.pi, math.pi)
    return F.add(context, color=s.color, location=location, turn=turn, **look)


def _object_mode(context):
    if context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def _select(context, ob):
    for o in context.selected_objects:
        o.select_set(False)
    if ob.visible_get():
        ob.select_set(True)
        context.view_layer.objects.active = ob


class SCALEPEOPLE_OT_add(bpy.types.Operator):
    bl_idname = "scale_people.add"
    bl_label = "Add at 3D Cursor"
    bl_description = "Adds one person with the feet at the 3D cursor"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        _object_mode(context)
        _select(context, _one(context, context.scene.cursor.location, 0.0))
        return {"FINISHED"}


class SCALEPEOPLE_OT_place(bpy.types.Operator):
    bl_idname = "scale_people.place"
    bl_label = "Place with Clicks"
    bl_description = "Click on floors, stairs or ground to put people there. Right click or Esc to stop"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == "VIEW_3D"

    def invoke(self, context, _event):
        _object_mode(context)
        self.area = context.area
        self.count = 0
        context.window.cursor_modal_set("CROSSHAIR")
        self._text(context)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _text(self, context):
        self.area.header_text_set(f"Scale People: click to place ({self.count} placed)   |   Ctrl+Z: remove the last one   |   Right click or Esc: stop")

    def _stop(self, context):
        context.window.cursor_modal_restore()
        self.area.header_text_set(None)
        return {"FINISHED"} if self.count else {"CANCELLED"}

    def modal(self, context, event):
        if event.type in {"RIGHTMOUSE", "ESC", "RET"} and event.value == "PRESS":
            return self._stop(context)
        region = next((r for r in self.area.regions if r.type == "WINDOW"), None)
        x, y = event.mouse_x, event.mouse_y
        # Sidebar, toolbar and header lie over the main region: leave clicks there alone.
        over = any(r.type != "WINDOW" and r.width > 1 and r.height > 1 and r.x <= x < r.x + r.width and r.y <= y < r.y + r.height for r in self.area.regions)
        inside = region and not over and region.x <= x < region.x + region.width and region.y <= y < region.y + region.height
        if event.type == "Z" and event.value == "PRESS" and (event.ctrl or event.oskey):
            if self.count:
                bpy.ops.ed.undo()
                self.count -= 1
                self._text(context)
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value in {"PRESS", "DOUBLE_CLICK"} and inside:
            spot = floor_under(context, region, self.area.spaces.active.region_3d, (x - region.x, y - region.y))
            if spot is None:
                self.report({"WARNING"}, "Nothing to stand on there")
                return {"RUNNING_MODAL"}
            point, turn = spot
            _select(context, _one(context, point, turn))
            self.count += 1
            bpy.ops.ed.undo_push(message="Place Person")
            self._text(context)
            return {"RUNNING_MODAL"}
        return {"PASS_THROUGH"}


def floor_under(context, region, rv3d, xy):
    """(point to stand on, direction towards the viewer) for a click, or None. Walls lead down to the floor in front of them."""
    direction = view3d_utils.region_2d_to_vector_3d(region, rv3d, xy)
    origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, xy)
    turn = math.atan2(-direction.x, direction.y) if abs(direction.z) < 0.999 else 0.0
    hit = F.ray(context, origin, direction)
    if hit:
        point, normal = hit
        if normal.dot(direction) > 0:
            normal = -normal
        if normal.z > 0.5:
            return point, turn
        below = F.ray(context, point + normal * 0.3, (0, 0, -1))
        if below:
            return below[0], turn
        return Vector((point.x + normal.x * 0.3, point.y + normal.y * 0.3, 0.0)), turn
    if direction.z * origin.z >= 0:
        return None
    return origin + direction * (-origin.z / direction.z), turn


class SCALEPEOPLE_OT_change(bpy.types.Operator):
    bl_idname = "scale_people.change"
    bl_label = "Change Selected"
    bl_description = "Gives the selected people the body, height, pose, clothes and colour above"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return bool(people(context))

    def execute(self, context):
        _object_mode(context)
        s = context.scene.scale_people
        for ob in people(context):
            F.change(context, ob, s.kind, s.outfit, s.headwear, s.pose, s.height, s.color)
        return {"FINISHED"}


class SCALEPEOPLE_OT_drop(bpy.types.Operator):
    bl_idname = "scale_people.drop"
    bl_label = "Drop to Floor"
    bl_description = "Puts the feet of the selected people on whatever is below them"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return bool(people(context))

    def execute(self, context):
        missed = 0
        for ob in people(context):
            m = ob.matrix_world.copy()
            hit = F.ray(context, m.translation + Vector((0, 0, 0.5)), (0, 0, -1))
            if hit:
                m.translation = hit[0]
                ob.matrix_world = m
            else:
                missed += 1
        if missed:
            self.report({"WARNING"}, f"Nothing below {missed} of them")
        return {"FINISHED"}


class SCALEPEOPLE_PT_main(bpy.types.Panel):
    bl_label = "Scale People"
    bl_idname = "SCALEPEOPLE_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Scale"

    def draw(self, context):
        s = context.scene.scale_people
        col = self.layout.column()
        col.use_property_split = True
        col.use_property_decorate = False
        col.prop(s, "vary")
        col.prop(s, "turn")
        col.prop(s, "color")
        sub = col.column()
        sub.active = not s.vary
        for n in ("kind", "height", "pose", "outfit", "headwear"):
            sub.prop(s, n)
        big = self.layout.column(align=True)
        big.scale_y = 1.3
        big.operator("scale_people.place", icon="RESTRICT_SELECT_OFF")
        big.operator("scale_people.add", icon="ADD")
        col = self.layout.column(align=True)
        col.operator("scale_people.change", icon="FILE_REFRESH")
        col.operator("scale_people.drop", icon="TRIA_DOWN_BAR")


def menu(self, _context):
    self.layout.operator("scale_people.add", text="Scale Person", icon="OUTLINER_OB_ARMATURE")


CLASSES = (SCALEPEOPLE_settings, SCALEPEOPLE_OT_add, SCALEPEOPLE_OT_place, SCALEPEOPLE_OT_change, SCALEPEOPLE_OT_drop, SCALEPEOPLE_PT_main)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.scale_people = PointerProperty(type=SCALEPEOPLE_settings)
    bpy.types.VIEW3D_MT_add.append(menu)


def unregister():
    bpy.types.VIEW3D_MT_add.remove(menu)
    del bpy.types.Scene.scale_people
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
