# ember knight: Claude's own rig for an asymmetric Tripo pose (one arm out, the other holding a greatsword upright).
# Skeleton from mesh measurements, distance skin weights, the sword rigid on its hand, poses keyed by world directions.
# Written by Claude (Opus 5.5).
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion, Matrix


def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def landmarks(cw, hot, blue):
    """front = +X, up = +Z, span = Y. Finds the free (straight) arm, the sword arm, the sword axis, legs."""
    z0, z1 = cw[:, 2].min(), cw[:, 2].max()
    Hh = z1 - z0
    legs = (np.abs(cw[:, 2] - (z0 + 0.23 * Hh)) < 0.02 * Hh) & ~blue & ~hot
    cs = float(np.median(cw[(np.abs(cw[:, 2] - (z0 + 0.95 * Hh)) < 0.03 * Hh), 1]))   # head centre
    ly = cw[legs, 1]
    legA = float(np.median(ly[ly < cs])) if (ly < cs).any() else cs - 0.08 * Hh
    legB = float(np.median(ly[ly > cs])) if (ly > cs).any() else cs + 0.08 * Hh
    # sword: hot (forge-glow) verts below the waist give the blade axis
    blade = hot & (cw[:, 2] < z0 + 0.58 * Hh) & (np.abs(cw[:, 1] - cs) > 0.15 * Hh)
    ax = np.median(cw[blade, :2], 0)
    side_sw = 1 if ax[1] > cs else -1
    rax = np.hypot(cw[:, 0] - ax[0], cw[:, 1] - ax[1])
    # fist: the densest band around the axis above the guard
    best, zf = 0, None
    for z in np.arange(z0 + 0.66 * Hh, z0 + 0.88 * Hh, 0.01 * Hh):
        n = ((np.abs(cw[:, 2] - z) < 0.01 * Hh) & (rax < 0.08 * Hh)).sum()
        if n > best:
            best, zf = n, z
    near = (np.abs(cw[:, 2] - zf) < 0.035 * Hh) & (rax < 0.06 * Hh)
    fist = cw[near].mean(0)
    # free arm: the band where the body is one unbroken strip on the other side
    bands = np.linspace(z0 + 0.6 * Hh, z0 + 0.92 * Hh, 33)
    best, zs = 0, None
    for zb in bands:
        m = (np.abs(cw[:, 2] - zb) < 0.01 * Hh) & (np.sign(cw[:, 1] - cs) == -side_sw) & ~blue
        if m.sum() > 10:
            w = np.abs(cw[m, 1] - cs).max()
            if w > best:
                best, zs = w, zb
    band = (np.abs(cw[:, 2] - zs) < 0.03 * Hh) & (np.sign(cw[:, 1] - cs) == -side_sw) & ~blue
    tip_free = cw[band][np.argmax(np.abs(cw[band, 1] - cs))]
    # torso half width under the arms (pauldrons excluded)
    tb = (np.abs(cw[:, 2] - (zs - 0.10 * Hh)) < 0.01 * Hh) & ~blue & (np.abs(cw[:, 1] - cs) < 0.25 * Hh) & (rax > 0.1 * Hh)
    tw = float(np.percentile(np.abs(cw[tb, 1] - cs), 95))
    sh_free = Vector((0.0, cs - side_sw * tw * 0.75, zs + 0.01 * Hh))
    sh_sw = Vector((-0.03 * Hh, cs + side_sw * tw * 0.75, zs + 0.01 * Hh))
    # elbow of the sword arm: the arm point farthest from the shoulder -> fist line, pulled back inside the limb
    armv = (np.sign(cw[:, 1] - cs) == side_sw) & (np.abs(cw[:, 1] - cs) > tw * 0.9) & (np.abs(cw[:, 2] - zs) < 0.12 * Hh) & ~blue & (rax > 0.05 * Hh)
    pa = cw[armv]
    a, b = np.array(sh_sw), np.array(fist)
    dd = seg_dist(pa, a, b)
    far = pa[np.argsort(-dd)[:40]].mean(0)
    t = float(np.clip(((far - a) @ (b - a)) / ((b - a) @ (b - a)), 0.2, 0.8))
    foot = a + t * (b - a)
    elbow = Vector(foot + 0.55 * (far - foot))
    L = dict(z0=float(z0), Hh=float(Hh), cs=cs, zs=float(zs), tw=tw, legA=legA, legB=legB, ax=ax, side_sw=side_sw,
             blade_z0=float(cw[blade, 2].min()),
             fist=Vector(fist), tip_free=Vector(tip_free), sh_free=sh_free, sh_sw=sh_sw, elbow_sw=elbow,
             guard_z=None)
    print('LANDMARKS', {k: (tuple(round(x, 3) for x in v) if hasattr(v, '__len__') else round(v, 3)) for k, v in L.items() if v is not None}, flush=True)
    return L


def make_skeleton(L):
    z0, Hh, cs, zs, tw = L['z0'], L['Hh'], L['cs'], L['zs'], L['tw']
    ss = L['side_sw']
    SW = 'L' if ss > 0 else 'R'      # facing +X, anatomical right is -Y
    FR = 'R' if SW == 'L' else 'L'
    V = lambda x, y, z: Vector((x, y, z))
    zh = z0 + 0.52 * Hh
    J = {}
    J['hips'] = (V(0, cs, zh), V(0, cs, zh + 0.06 * Hh))
    J['spine'] = (J['hips'][1], V(-0.01 * Hh, cs, zh + 0.16 * Hh))
    J['chest'] = (J['spine'][1], V(-0.01 * Hh, cs, zs - 0.02 * Hh))
    J['neck'] = (J['chest'][1], V(0, cs, zs + 0.06 * Hh))
    J['head'] = (J['neck'][1], V(0, cs, zs + 0.17 * Hh))
    # free arm, straight
    tip = L['tip_free']
    a = L['sh_free']
    up0 = a + (tip - a) * 0.12
    J[f'shoulder.{FR}'] = (V(0, cs - ss * tw * 0.2, zs - 0.01 * Hh), up0)
    J[f'upper_arm.{FR}'] = (up0, up0 + (tip - up0) * 0.45)
    J[f'forearm.{FR}'] = (J[f'upper_arm.{FR}'][1], up0 + (tip - up0) * 0.80)
    J[f'hand.{FR}'] = (J[f'forearm.{FR}'][1], tip.copy())
    # sword arm, bent; the hand bone runs from the wrist through the fist
    a = L['sh_sw']
    el = L['elbow_sw']
    fi = L['fist']
    wr = el + (fi - el) * 0.70
    J[f'shoulder.{SW}'] = (V(0, cs + ss * tw * 0.2, zs - 0.01 * Hh), a)
    J[f'upper_arm.{SW}'] = (a, el)
    J[f'forearm.{SW}'] = (el, wr)
    J[f'hand.{SW}'] = (wr, fi + (fi - el).normalized() * 0.03 * Hh)
    # the sword: its own bone from the fist to the blade tip, so the wrist can turn the blade
    J['sword'] = (fi.copy(), V(L['ax'][0], L['ax'][1], L['blade_z0']))
    for sd, leg in ((('L' if L['legB'] > cs else 'R'), L['legB']), (('R' if L['legB'] > cs else 'L'), L['legA'])):
        J[f'thigh.{sd}'] = (V(0, cs + (leg - cs) * 0.9, zh), V(0.005 * Hh, leg, z0 + 0.28 * Hh))
        J[f'shin.{sd}'] = (J[f'thigh.{sd}'][1], V(-0.005 * Hh, leg, z0 + 0.05 * Hh))
        J[f'foot.{sd}'] = (J[f'shin.{sd}'][1], V(0.07 * Hh, leg, z0 + 0.01 * Hh))
    parent = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck'}
    for sd in 'RL':
        parent.update({f'shoulder.{sd}': 'chest', f'upper_arm.{sd}': f'shoulder.{sd}', f'forearm.{sd}': f'upper_arm.{sd}',
                       f'hand.{sd}': f'forearm.{sd}', f'thigh.{sd}': 'hips', f'shin.{sd}': f'thigh.{sd}', f'foot.{sd}': f'shin.{sd}'})
    parent['sword'] = f'hand.{SW}'
    return J, parent, SW, FR


def build(body, cw, hot, blue, name='CHARACTER_RIG'):
    sc = bpy.context.scene
    L = landmarks(cw, hot, blue)
    J, parent, SW, FR = make_skeleton(L)
    L['SW'], L['FR'] = SW, FR
    ad = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, ad)
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for n, (h, t) in J.items():
        b = ad.edit_bones.new(n)
        b.head, b.tail = h, t
    for n, p in parent.items():
        ad.edit_bones[n].parent = ad.edit_bones[p]
        ad.edit_bones[n].use_connect = (ad.edit_bones[n].head - ad.edit_bones[p].tail).length < 1e-4
    bpy.ops.object.mode_set(mode='OBJECT')
    names = list(J.keys())
    D = np.stack([seg_dist(cw, np.array(J[n][0]), np.array(J[n][1])) for n in names], 1)
    side = np.sign(cw[:, 1] - L['cs'])
    for j, n in enumerate(names):
        if n[-2:] in ('.R', '.L'):
            sg = L['side_sw'] if n.endswith('.' + SW) else -L['side_sw']
            D[side != sg, j] += 10 * L['Hh']
    w = 1.0 / np.maximum(D, 1e-4) ** 4
    top = np.argsort(-w, 1)[:, :3]
    mask = np.zeros_like(w, bool)
    np.put_along_axis(mask, top, True, 1)
    w = np.where(mask, w, 0)
    w /= w.sum(1, keepdims=True)
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    for j, n in enumerate(names):
        vg = body.vertex_groups.new(name=n)
        for vi in np.nonzero(w[:, j] > 0.01)[0]:
            vg.add([int(vi)], float(w[vi, j]), 'REPLACE')
    body.parent = arm
    body.modifiers.new('ARMATURE', 'ARMATURE').object = arm
    return arm, L


def order(arm):
    out = []

    def walk(b):
        out.append(b.name)
        for c in b.children:
            walk(c)
    for b in arm.data.bones:
        if b.parent is None:
            walk(b)
    return out


def solve(arm, spec):
    """spec: bone -> Vector (aim the bone's +Y at this armature-space direction, shortest turn)
                  | (Vector d, Vector sec, Vector rest_sec) (aim +Y at d and turn so rest_sec goes to sec)
                  | Quaternion (local rotation as is). Returns local quaternions."""
    ql, posed = {}, {}
    for n in order(arm):
        b = arm.data.bones[n]
        off = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()
        base = (posed[b.parent.name] @ off) if b.parent else off
        q = Quaternion()
        if n in spec:
            v = spec[n]
            Q0 = base.to_quaternion()
            if isinstance(v, Quaternion):
                q = v
            elif isinstance(v, tuple):
                d, sec, rs = (Vector(x).normalized() for x in v)
                # rest frame of the bone in armature space under its posed parent
                y0 = Q0 @ Vector((0, 1, 0))
                s0 = (rs - y0 * rs.dot(y0)).normalized()
                s1 = (sec - d * sec.dot(d)).normalized()
                M0 = Matrix((y0, s0, y0.cross(s0))).transposed()
                M1 = Matrix((d, s1, d.cross(s1))).transposed()
                qw = (M1 @ M0.inverted()).to_quaternion()
                q = Q0.inverted() @ qw @ Q0
            else:
                cur = Q0 @ Vector((0, 1, 0))
                qw = cur.rotation_difference(Vector(v).normalized())
                q = Q0.inverted() @ qw @ Q0
        ql[n] = q
        posed[n] = base @ q.to_matrix().to_4x4()
    return ql


def key(arm, frame, spec, hips_loc=None):
    for n, q in solve(arm, spec).items():
        pb = arm.pose.bones[n]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = q
        pb.keyframe_insert('rotation_quaternion', frame=frame)
    pb = arm.pose.bones['hips']
    pb.location = arm.data.bones['hips'].matrix_local.to_3x3().inverted() @ Vector(hips_loc or (0, 0, 0))
    pb.keyframe_insert('location', frame=frame)
