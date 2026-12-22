# SPDX-License-Identifier: GPL-3.0-or-later
"""Poses as limb directions. A direction is (outwards, forwards, upwards) seen from the body, any length."""
import math
from mathutils import Matrix, Quaternion, Vector

DOWN = (0.05, 0.0, -1)
_ARM = ((0.13, -0.03, -1), (0.05, 0.12, -1))
_LEG = ((0.04, 0.0, -1), (0.02, -0.02, -1))


def _p(label, torso=(0, 0, 0), head=(0, 0), L=_ARM, R=_ARM, legL=_LEG, legR=_LEG, feet=(0, 0), body=0, seat=False):
    """torso: lean forwards, turn left, tilt to the left. head: nod, turn left. feet: toes down, left and right. body: lie back, degrees."""
    return dict(label=label, torso=torso, head=head, L=L, R=R, legL=legL, legR=legR, feet=feet, body=body, seat=seat)


POSES = {
    "STAND": _p("Standing", legL=((0.05, 0.01, -1), (0.03, -0.02, -1))),
    "RELAXED": _p("Standing, weight on one leg", (0, 4, 3), (2, 12), ((0.16, 0.02, -1), (0.0, 0.25, -1)), ((0.13, -0.06, -1), (0.04, 0.14, -1)), ((0.20, 0.12, -1), (0.08, -0.06, -1)), ((-0.04, 0.0, -1), (0.0, 0.0, -1))),
    "CONFIDENT": _p("Hands on hips", (-2, 0, 0), (-3, 0), ((0.85, -0.30, -0.80), (-0.95, 0.45, -0.30)), ((0.85, -0.30, -0.80), (-0.95, 0.45, -0.30)), ((0.16, 0, -1), (0.10, -0.02, -1)), ((0.16, 0, -1), (0.10, -0.02, -1))),
    "ARMS_CROSSED": _p("Arms crossed", (-2, 0, 0), (0, -8), ((0.24, 0.24, -0.95), (-1, 0.42, 0.10)), ((0.24, 0.16, -0.95), (-1, 0.60, 0.22)), ((0.10, 0.02, -1), (0.06, -0.02, -1)), ((0.12, 0, -1), (0.06, -0.02, -1))),
    "TALK": _p("Talking, hand raised", (3, -6, 0), (2, -4), ((0.18, 0.10, -1), (0.10, 0.75, -0.35)), ((0.32, 0.30, -0.9), (0.25, 0.80, 0.55)), ((0.10, 0.06, -1), (0.05, -0.05, -1))),
    "PHONE": _p("Looking at a phone", (5, 0, 0), (28, 0), ((0.13, -0.03, -1), (0.05, 0.12, -1)), ((0.14, 0.22, -1), (-0.32, 0.90, 0.42)), ((0.10, 0.06, -1), (0.05, -0.05, -1))),
    "WALK": _p("Walking", (4, 6, 0), (0, -4), ((0.10, -0.42, -1), (0.05, -0.12, -1)), ((0.10, 0.36, -1), (0.0, 0.75, -0.95)), ((0.0, 0.46, -1), (0.0, 0.30, -1)), ((0.0, -0.32, -1), (0.0, -0.66, -1)), (-14, 26)),
    "SIT": _p("Sitting", (3, 0, 0), (2, 0), ((0.12, 0.36, -0.95), (-0.05, 0.92, -0.42)), ((0.12, 0.36, -0.95), (-0.05, 0.92, -0.42)), ((0.14, 1, -0.06), (0.03, 0.04, -1)), ((0.14, 1, -0.06), (0.03, 0.04, -1)), seat=True),
}


def _dir(v, side):
    return Vector((v[0] * (1 if side == "L" else -1), -v[1], v[2])).normalized()


def _x(deg):
    return Quaternion((1, 0, 0), math.radians(deg))


def rotations(pose, bones):
    """World rotation of every bone, in armature space, as {name: Quaternion}."""
    lean, turn, tilt = pose["torso"]
    full = Quaternion((0, 0, 1), math.radians(turn)) @ Quaternion((0, 1, 0), math.radians(tilt)) @ _x(lean)
    q = {"hips": Quaternion().slerp(full, 0.12), "spine": Quaternion().slerp(full, 0.55), "chest": full}
    nod, look = pose["head"]
    face = Quaternion((0, 0, 1), math.radians(turn * 0.5 + look)) @ Quaternion((0, 1, 0), math.radians(tilt * 0.4)) @ _x(lean * 0.55 + nod)
    q["neck"] = full.slerp(face, 0.5)
    q["head"] = face
    for i, s in enumerate(("L", "R")):
        for n, v in (("upper_arm.", pose[s][0]), ("forearm.", pose[s][1]), ("thigh.", pose["leg" + s][0]), ("shin.", pose["leg" + s][1])):
            a, b = bones[n + s][:2]
            rest = (b - a).normalized()
            parent = q["chest"] if n == "upper_arm." else q["upper_arm." + s] if n == "forearm." else q["hips"] if n == "thigh." else q["thigh." + s]
            now = parent @ rest
            q[n + s] = now.rotation_difference(_dir(v, s)) @ parent
        q["hand." + s] = q["forearm." + s]
        q["foot." + s] = _x(pose["feet"][i])
    if pose["body"]:
        back = _x(-pose["body"])
        q = {n: back @ v for n, v in q.items()}
    return q


def local_rotations(q, bones, rest):
    """Armature-space rotations -> values for pose_bone.rotation_quaternion. rest: {name: 3x3 matrix of the bone}."""
    out = {}
    for n, (_, _, parent, _) in bones.items():
        delta = (q[parent].inverted() @ q[n]) if parent else q[n]
        b = rest[n].to_quaternion()
        out[n] = b.inverted() @ delta @ b
    return out
