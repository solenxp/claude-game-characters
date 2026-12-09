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


def _central_half(vals, c, step):
    """half-width of the contiguous occupied run around c (ignores chains hanging apart from the body)"""
    if len(vals) == 0:
        return 0.0
    lo, hi = vals.min(), vals.max()
    nb = max(1, int((hi - lo) / step) + 1)
    occ = np.zeros(nb, bool)
    occ[((vals - lo) / step).astype(int).clip(0, nb - 1)] = True
    ci = int(np.clip((c - lo) / step, 0, nb - 1))
    a = b = ci
    while a > 0 and occ[a - 1]:
        a -= 1
    while b < nb - 1 and occ[b + 1]:
        b += 1
    return max(abs(lo + a * step - c), abs(lo + (b + 1) * step - c))


def landmarks(cw):
    """T-pose landmarks. Span axis = the wider horizontal axis. Things hanging from the hands
    (chains, a lantern) are ignored: the arm line is the band where the body is one unbroken strip."""
    ext = cw.max(0) - cw.min(0)
    S = 1 if ext[1] > ext[0] else 0          # span axis
    F = 1 - S                                # forward axis
    z0, z1 = cw[:, 2].min(), cw[:, 2].max()
    Hh = z1 - z0
    cs = float(np.median(cw[:, S]))
    cf = float(np.median(cw[:, F]))
    step = 0.008 * Hh
    bands = np.linspace(z0 + 0.5 * Hh, z0 + 0.9 * Hh, 41)
    widths = []
    for zb in bands:
        m = np.abs(cw[:, 2] - zb) < 0.01 * Hh
        widths.append(_central_half(cw[m, S], cs, step) if m.sum() > 10 else 0)
    zs = float(bands[int(np.argmax(widths))])
    arm_band = np.abs(cw[:, 2] - zs) < 0.03 * Hh
    tipR = float(cw[arm_band, S].max())
    tipL = float(cw[arm_band, S].min())
    tb = np.abs(cw[:, 2] - (zs - 0.08 * Hh)) < 0.01 * Hh
    tw = _central_half(cw[tb, S], cs, step) * 0.9
    kb = (np.abs(cw[:, 2] - (z0 + 0.25 * Hh)) < 0.01 * Hh) & (np.abs(cw[:, S] - cs) < tw * 1.3)
    lr = cw[kb, S]
    legR = float(np.median(lr[lr > cs])) if (lr > cs).any() else cs + 0.08 * Hh
    legL = float(np.median(lr[lr < cs])) if (lr < cs).any() else cs - 0.08 * Hh
    print('LANDMARKS', dict(zs=round(zs - z0, 3), tipR=round(tipR, 3), tipL=round(tipL, 3), tw=round(tw, 3), legR=round(legR, 3), legL=round(legL, 3)), flush=True)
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


def motions(arm, L, lside='R'):
    """idle (lantern held up in front, heavy chain hanging to the floor) and a lantern swing.
    lside = the side whose hand holds the lantern chain; the other hand holds the heavy chain."""
    ad = arm.animation_data_create()
    out = {}
    o = 'L' if lside == 'R' else 'R'
    D = lambda a, b, c: ('dir', (a, b, c))
    R = lambda a, b=0, c=0: ('rot', (a, b, c))
    tw = 1 if lside == 'R' else -1   # twist sign towards the lantern side

    def P(lan, chn, **kw):
        p = {
            f'shoulder.{lside}': R(0), f'shoulder.{o}': R(0),
            f'upper_arm.{lside}': lan[0], f'forearm.{lside}': lan[1], f'hand.{lside}': lan[2],
            f'upper_arm.{o}': chn[0], f'forearm.{o}': chn[1], f'hand.{o}': chn[2],
        }
        for k, v in kw.items():
            p[k.replace('_X', '.' + lside).replace('_Y', '.' + o)] = v
        return p

    LAN_HOLD = (D(0.40, 0.45, -0.80), D(0.85, 0.05, 0.45), D(0.85, 0.0, 0.40))
    LAN_HOLD2 = (D(0.42, 0.47, -0.78), D(0.85, 0.08, 0.50), D(0.85, 0.02, 0.42))
    CHN_DOWN = (D(0.10, 0.45, -0.90), D(0.30, 0.30, -0.90), D(0.30, 0.25, -0.90))
    CHN_DOWN2 = (D(0.14, 0.47, -0.88), D(0.34, 0.30, -0.88), D(0.34, 0.25, -0.88))
    LAN_BACK = (D(-0.55, 0.45, -0.70), D(-0.60, 0.25, -0.75), D(-0.55, 0.2, -0.8))
    LAN_UP = (D(0.85, 0.30, 0.40), D(0.75, 0.05, 0.65), D(0.7, 0.0, 0.7))
    CHN_BACK = (D(-0.20, 0.45, -0.85), D(-0.10, 0.35, -0.90), D(-0.1, 0.3, -0.9))
    legs0 = dict(thigh_X=D(0.0, 0.18, -1), shin_X=D(0.0, 0.1, -1), thigh_Y=D(0.0, 0.18, -1), shin_Y=D(0.0, 0.1, -1))
    step = dict(thigh_X=D(0.40, 0.18, -1), shin_X=D(-0.05, 0.1, -1), thigh_Y=D(-0.30, 0.15, -1), shin_Y=D(-0.40, 0.1, -1))

    def clip(name, keys, rng):
        act = bpy.data.actions.new(name)
        ad.action = act
        for f, spec in keys:
            key_pose(arm, f, spec, L)
        act.use_fake_user = True
        act.frame_range = rng
        out[name] = act

    cyc = [
        (1, P(LAN_HOLD, CHN_DOWN, chest=R(0), head=R(0), **legs0)),
        (30, P(LAN_HOLD2, CHN_DOWN2, chest=R(-2, 4 * tw), head=R(-6, 12 * tw), **legs0)),
        (60, P(LAN_HOLD, CHN_DOWN, chest=R(0), head=R(0), **legs0)),
        (90, P(LAN_HOLD2, CHN_DOWN2, chest=R(-2, -3 * tw), head=R(-4, -8 * tw), **legs0)),
    ]
    # two and a bit cycles, so a 240 frame turntable never loops back (the chains would jump)
    clip('relax', [(f + 120 * r, sp) for r in range(3) for f, sp in cyc] + [(361, cyc[0][1])], (1, 300))
    # swing: the lantern goes back, the body coils, a step in, then an upward swing that throws the lantern forward
    clip('swing', [
        (1, P(LAN_HOLD, CHN_DOWN, chest=R(0), head=R(0), **legs0)),
        (22, P(LAN_BACK, CHN_DOWN, spine=R(2, 8 * tw), chest=R(4, 14 * tw), head=R(-8, -10 * tw), **legs0)),
        (30, P(LAN_BACK, CHN_DOWN, spine=R(3, 9 * tw), chest=R(5, 15 * tw), head=R(-8, -10 * tw), **legs0)),
        (40, P(LAN_UP, CHN_BACK, spine=R(6, -8 * tw), chest=R(8, -14 * tw), head=R(-4, 6 * tw), **step)),
        (62, P(LAN_UP, CHN_BACK, spine=R(5, -7 * tw), chest=R(6, -12 * tw), head=R(-6, 4 * tw), **step)),
        (92, P(LAN_HOLD, CHN_DOWN, chest=R(0), head=R(0), **legs0)),
    ], (1, 92))
    return out
