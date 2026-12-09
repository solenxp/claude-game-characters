# Claude's own rig for a T-pose biped mesh: skeleton from mesh proportions, distance-based skin weights,
# keyframed motions. Used by build.py when the glb comes without an armature.  Written by Claude (Opus 5.5).
import bpy, math
import numpy as np
from mathutils import Vector, Euler, Quaternion


def _co(body):
    me = body.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    mw = np.array(body.matrix_world)
    return co @ mw[:3, :3].T + mw[:3, 3]


def landmarks(cw):
    """T-pose landmarks. Span axis = the wider horizontal axis."""
    ext = cw.max(0) - cw.min(0)
    S = 1 if ext[1] > ext[0] else 0          # span axis
    F = 1 - S                                # forward axis
    z0, z1 = cw[:, 2].min(), cw[:, 2].max()
    Hh = z1 - z0
    cs = float(np.median(cw[:, S]))
    cf = float(np.median(cw[:, F]))
    # shoulder line = height band with the widest span (the arms)
    bands = np.linspace(z0 + 0.5 * Hh, z0 + 0.9 * Hh, 41)
    widths = []
    for zb in bands:
        m = np.abs(cw[:, 2] - zb) < 0.01 * Hh
        widths.append(np.ptp(cw[m, S]) if m.sum() > 10 else 0)
    zs = float(bands[int(np.argmax(widths))])
    arm_band = np.abs(cw[:, 2] - zs) < 0.06 * Hh
    tipR = float(cw[arm_band, S].max())
    tipL = float(cw[arm_band, S].min())
    # torso half-width at chest height below the arms
    tb = np.abs(cw[:, 2] - (zs - 0.08 * Hh)) < 0.01 * Hh
    tw = float(np.percentile(np.abs(cw[tb, S] - cs), 90))
    # legs: at knee height, find the two clusters
    kb = np.abs(cw[:, 2] - (z0 + 0.25 * Hh)) < 0.01 * Hh
    lr = cw[kb, S]
    legR = float(np.median(lr[lr > cs])) if (lr > cs).any() else cs + 0.08 * Hh
    legL = float(np.median(lr[lr < cs])) if (lr < cs).any() else cs - 0.08 * Hh
    return dict(S=S, F=F, z0=z0, Hh=Hh, cs=cs, cf=cf, zs=zs, tipR=tipR, tipL=tipL, tw=tw, legR=legR, legL=legL)


def make_skeleton(L):
    S, F, z0, Hh, cs, cf = L['S'], L['F'], L['z0'], L['Hh'], L['cs'], L['cf']

    def P(s, z, f=0.0):
        v = [0.0, 0.0, 0.0]
        v[S] = s
        v[F] = cf + f
        v[2] = z
        return Vector(v)
    zs = L['zs']
    zh = z0 + 0.50 * Hh
    J = {}
    J['hips'] = (P(cs, zh), P(cs, zh + 0.06 * Hh))
    J['spine'] = (J['hips'][1], P(cs, zh + 0.15 * Hh))
    J['chest'] = (J['spine'][1], P(cs, zs - 0.02 * Hh))
    J['neck'] = (J['chest'][1], P(cs, zs + 0.05 * Hh))
    J['head'] = (J['neck'][1], P(cs, zs + 0.17 * Hh))
    for side, tip, leg in (('R', L['tipR'], L['legR']), ('L', L['tipL'], L['legL'])):
        sg = 1 if tip > cs else -1
        sh = cs + sg * L['tw'] * 0.45
        up = cs + sg * (L['tw'] * 1.05)
        reach = abs(tip - up)
        el = up + sg * reach * 0.42
        wr = up + sg * reach * 0.80
        J[f'shoulder.{side}'] = (P(sh, zs - 0.01 * Hh), P(up, zs))
        J[f'upper_arm.{side}'] = (P(up, zs), P(el, zs))
        J[f'forearm.{side}'] = (P(el, zs), P(wr, zs))
        J[f'hand.{side}'] = (P(wr, zs), P(tip, zs))
        J[f'thigh.{side}'] = (P(cs + sg * abs(leg - cs) * 0.9, zh), P(leg, z0 + 0.27 * Hh))
        J[f'shin.{side}'] = (P(leg, z0 + 0.27 * Hh), P(leg, z0 + 0.05 * Hh))
        J[f'foot.{side}'] = (P(leg, z0 + 0.05 * Hh), P(leg, z0 + 0.01 * Hh, 0.07 * Hh))
    parent = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck'}
    for sd in 'RL':
        parent.update({f'shoulder.{sd}': 'chest', f'upper_arm.{sd}': f'shoulder.{sd}', f'forearm.{sd}': f'upper_arm.{sd}',
                       f'hand.{sd}': f'forearm.{sd}', f'thigh.{sd}': 'hips', f'shin.{sd}': f'thigh.{sd}', f'foot.{sd}': f'shin.{sd}'})
    return J, parent


def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def build(body):
    sc = bpy.context.scene
    cw = _co(body)
    L = landmarks(cw)
    J, parent = make_skeleton(L)
    ad = bpy.data.armatures.new('CHARACTER_RIG')
    arm = bpy.data.objects.new('CHARACTER_RIG', ad)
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
    # skin weights: inverse distance to bone segments, sharpened, top-3, limbs kept off the torso
    print('AR skeleton', flush=True)
    names = list(J.keys())
    D = np.stack([seg_dist(cw, np.array(J[n][0]), np.array(J[n][1])) for n in names], 1)
    S = L['S']
    side = np.sign(cw[:, S] - L['cs'])
    for j, n in enumerate(names):
        if n.endswith('.R') or n.endswith('.L'):
            sg = np.sign(J[n][1][S] - L['cs'])
            D[side != sg, j] += 10 * L['Hh']      # never weight the right arm onto the left side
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
        idx = np.nonzero(w[:, j] > 0.01)[0]
        for vi in idx:
            vg.add([int(vi)], float(w[vi, j]), 'REPLACE')
    print('AR weights set', flush=True)
    body.parent = arm
    mod = body.modifiers.new('ARMATURE', 'ARMATURE')
    mod.object = arm
    return arm, L


def _order(arm):
    out = []

    def walk(b):
        out.append(b.name)
        for c in b.children:
            walk(c)
    for b in arm.data.bones:
        if b.parent is None:
            walk(b)
    return out


def solve_pose(arm, spec, L):
    """spec: bone -> ('dir', (front, side, up)) aims the bone in armature space (side = towards that bone's own side),
    or ('rot', (lean_fwd, twist, bend_side)) degrees in the bone's own frame. Returns local quaternions."""
    S, F = L['S'], L['F']
    front_sign = 1.0  # this mesh faces +X (render with FACE=-90 shows the mask)
    q_local = {}
    posed = {}
    for n in _order(arm):
        b = arm.data.bones[n]
        off = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()
        base = (posed[b.parent.name] @ off) if b.parent else off
        q = Quaternion()
        if n in spec:
            kind, v = spec[n]
            Q0 = base.to_quaternion()
            if kind == 'dir':
                fwd, side, up = v
                sgn = 1.0 if n.endswith('.R') else -1.0
                if not (n.endswith('.R') or n.endswith('.L')):
                    sgn = 1.0
                d = [0.0, 0.0, 0.0]
                d[F] = front_sign * fwd
                d[S] = sgn * side * (1 if L['tipR'] > L['cs'] else -1)
                d[2] = up
                d = Vector(d).normalized()
                cur = Q0 @ Vector((0, 1, 0))
                qw = cur.rotation_difference(d)
                q = Q0.inverted() @ qw @ Q0
            else:
                lean, twist, bend = (math.radians(x) for x in v)
                q = Euler((bend, twist, lean), 'ZYX').to_quaternion()
        q_local[n] = q
        posed[n] = base @ q.to_matrix().to_4x4()
    return q_local


def key_pose(arm, frame, spec, L):
    ql = solve_pose(arm, spec, L)
    for n, q in ql.items():
        pb = arm.pose.bones[n]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = q
        pb.keyframe_insert('rotation_quaternion', frame=frame)


def motions(arm, L):
    ad = arm.animation_data_create()
    out = {}
    REST = {
        'upper_arm.R': ('dir', (0.05, 0.28, -1)), 'forearm.R': ('dir', (0.25, 0.12, -1)), 'hand.R': ('dir', (0.25, 0.1, -1)),
        'upper_arm.L': ('dir', (0.05, 0.28, -1)), 'forearm.L': ('dir', (0.25, 0.12, -1)), 'hand.L': ('dir', (0.25, 0.1, -1)),
        'shoulder.R': ('rot', (0, 0, 0)), 'shoulder.L': ('rot', (0, 0, 0)),
    }

    def P(**kw):
        p = dict(REST)
        for k, v in kw.items():
            p[k.replace('_R', '.R').replace('_L', '.L')] = v
        return p

    def clip(name, keys, rng):
        act = bpy.data.actions.new(name)
        ad.action = act
        for f, spec in keys:
            key_pose(arm, f, spec, L)
        act.use_fake_user = True
        act.frame_range = rng
        out[name] = act

    R = lambda a, b=0, c=0: ('rot', (a, b, c))
    D = lambda a, b, c: ('dir', (a, b, c))
    clip('relax', [
        (1, P(chest=R(0), head=R(0))),
        (23, P(chest=R(-2, 3), head=R(-6, 10), forearm_R=D(0.3, 0.1, -1))),
        (46, P(chest=R(0), head=R(0))),
        (68, P(chest=R(-2, -3), head=R(-6, -10), forearm_L=D(0.3, 0.1, -1))),
        (91, P(chest=R(0), head=R(0))),
    ], (1, 91))
    # iai: head lifts, hand crosses to the hilt, the body coils, then a fast horizontal cut and a held finish
    coil = dict(upper_arm_R=D(0.75, 0.15, -0.65), forearm_R=D(0.8, -0.55, -0.3), hand_R=D(0.6, -0.75, -0.3),
                upper_arm_L=D(0.2, 0.2, -1), forearm_L=D(0.45, 0.1, -0.9),
                spine=R(4, 10), chest=R(6, 12), head=R(-12, -8),
                thigh_R=D(0.25, 0.25, -1), shin_R=D(-0.15, 0.1, -1), thigh_L=D(-0.15, 0.2, -1), shin_L=D(-0.25, 0.1, -1))
    cut = dict(upper_arm_R=D(0.6, 0.75, -0.08), forearm_R=D(0.7, 0.7, 0.0), hand_R=D(0.7, 0.7, 0.0),
               upper_arm_L=D(0.0, 0.3, -1), forearm_L=D(0.15, 0.2, -1),
               spine=R(6, -12), chest=R(6, -18), head=R(-6, 10),
               thigh_R=D(0.45, 0.3, -1), shin_R=D(-0.2, 0.1, -1), thigh_L=D(-0.35, 0.2, -1), shin_L=D(-0.15, 0.05, -1))
    clip('slash', [
        (1, P(chest=R(0), head=R(0))),
        (16, P(head=R(-18, 0), chest=R(-3, 0))),
        (34, P(**coil)),
        (44, P(**coil)),
        (51, P(**cut)),
        (80, P(**cut)),
        (110, P(chest=R(0), head=R(0))),
    ], (1, 110))
    return out
