"""Tiny BVH reader (CMU / Hahne 2010 conversion): joints, offsets and per-frame world rotations and positions.
Converts the BVH's Y-up, facing +Z space to Blender's Z-up space; the subject then faces -Y like the mannequin."""
import math
import bpy  # noqa: F401  (makes mathutils importable from the bpy module)
import numpy as np
from mathutils import Matrix, Vector, Quaternion

C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))       # BVH (x, y, z) -> Blender (x, -z, y)
CI = C.transposed()


class Joint:
    def __init__(self, name, parent):
        self.name, self.parent, self.children = name, parent, []
        self.offset = Vector((0, 0, 0)); self.channels = []; self.end = None


def _axis_rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


class BVH:
    def __init__(self, path):
        tok = open(path).read().split()
        i = 0; stack = []; pending = None; self.joints = []; self.by = {}
        while tok[i] != "MOTION":
            t = tok[i]
            if t in ("ROOT", "JOINT"):
                j = Joint(tok[i + 1], stack[-1] if stack else None)
                if j.parent: j.parent.children.append(j)
                self.joints.append(j); self.by[j.name] = j; pending = j; i += 2; continue
            if t == "End": pending = None; i += 2; continue                 # End Site
            if t == "{": stack.append(pending); i += 1; continue
            if t == "}": stack.pop(); i += 1; continue
            if t == "OFFSET":
                v = Vector([float(x) for x in tok[i + 1:i + 4]])
                if stack[-1] is None: stack[-2].end = v
                else: stack[-1].offset = v
                i += 4; continue
            if t == "CHANNELS":
                n = int(tok[i + 1]); stack[-1].channels = tok[i + 2:i + 2 + n]; i += 2 + n; continue
            i += 1
        self.frames = int(tok[i + 2]); self.dt = float(tok[i + 5])
        data = np.array(tok[i + 6:], dtype=float)
        nch = sum(len(j.channels) for j in self.joints)
        self.data = data[:self.frames * nch].reshape(self.frames, nch)
        self.col = {}; c = 0
        for j in self.joints:
            self.col[j.name] = c; c += len(j.channels)

    def local(self, j, f):
        """(rotation 3x3, translation or None) of joint j at frame f, in BVH space."""
        row = self.data[f]; c = self.col[j.name]; R = Matrix.Identity(3); pos = None
        for k, ch in enumerate(j.channels):
            v = row[c + k]
            if ch.endswith("rotation"): R = R @ _axis_rot(ch[0], v)
            else:
                pos = pos or [0.0, 0.0, 0.0]; pos["XYZ".index(ch[0])] = v
        return R, (Vector(pos) if pos else None)

    def world(self, f):
        """{joint: (world rotation 3x3, world head position)} at frame f, in Blender space (BVH units)."""
        raw = {}
        for j in self.joints:                                             # file order: parents first
            R, p = self.local(j, f)
            if j.parent is None:
                Rw = R; head = p if p is not None else j.offset
            else:
                PR, Ph = raw[j.parent.name]
                Rw = PR @ R; head = Ph + PR @ j.offset
            raw[j.name] = (Rw, head)
        return {n: (C @ Rw @ CI, C @ h) for n, (Rw, h) in raw.items()}

    def rest_dir(self, name):
        """Blender-space direction of the joint's segment at rest (towards its first child or end site)."""
        j = self.by[name]
        while True:                                   # zero-length links (LHipJoint, FingerBase...) pass to their child
            v = j.children[0].offset if j.children else (j.end if j.end is not None else Vector((0, 0, 1)))
            if v.length > 1e-6 or not j.children: break
            j = j.children[0]
        return (C @ v).normalized()

    def rest_head(self, name):
        j = self.by[name]; p = Vector((0, 0, 0))
        while j: p += j.offset; j = j.parent
        return C @ p
