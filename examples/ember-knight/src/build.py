# ember knight: tripo glb -> game-ready character, claude's own rig, sword on its own bone, cloak on verlet physics.
# Written by Claude (Opus 5.5).
# blender -b --factory-startup -P build.py -- <raw.glb> <out.blend> <stats.json> [target_tris]
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector, Quaternion

sys.stdout.reconfigure(line_buffering=True)
argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT_BLEND, OUT_STATS = argv[0], argv[1], argv[2]
TARGET_TRIS = int(argv[3]) if len(argv) > 3 else 60000
stats = {}
T0 = time.time()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import knight_rig as kr  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
body = max((o for o in sc.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in list(sc.objects):
    if o is not body:
        bpy.data.objects.remove(o)
_mw = body.matrix_world.copy()
body.parent = None
body.matrix_world = _mw
bpy.context.view_layer.objects.active = body
body.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


stats['tripo_tris'] = tris(body)
stats['tripo_verts'] = len(body.data.vertices)
bm = bmesh.new()
bm.from_mesh(body.data)
before = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
stats['welded_verts'] = before - len(bm.verts)
bm.to_mesh(body.data)
bm.free()
dec = body.modifiers.new('DECIMATE', 'DECIMATE')
dec.ratio = min(1.0, TARGET_TRIS / max(1, tris(body)))
bpy.ops.object.modifier_apply(modifier='DECIMATE')
stats['final_tris'] = tris(body)
stats['final_verts'] = len(body.data.vertices)
print('DECIMATED', stats['final_tris'], round(time.time() - T0, 1))

# ---- colour per vertex from the base colour texture ----
me = body.data
nv = len(me.vertices)
cw = np.empty(nv * 3, np.float32)
me.vertices.foreach_get('co', cw)
cw = cw.reshape(-1, 3)
mat = body.material_slots[0].material
img = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links))
W_, H_ = img.size
px = np.empty(W_ * H_ * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(H_, W_, 4)
uv = np.empty(len(me.loops) * 2, np.float32)
me.uv_layers.active.data.foreach_get('uv', uv)
uv = uv.reshape(-1, 2)
lv = np.empty(len(me.loops), np.int32)
me.loops.foreach_get('vertex_index', lv)
col = px[np.clip((uv[:, 1] % 1.0) * (H_ - 1), 0, H_ - 1).astype(int), np.clip((uv[:, 0] % 1.0) * (W_ - 1), 0, W_ - 1).astype(int), :3]
acc = np.zeros((nv, 3))
cnt = np.zeros(nv)
np.add.at(acc, lv, col)
np.add.at(cnt, lv, 1)
vc = acc / np.maximum(cnt, 1)[:, None]
r_, g_, b_ = vc.T
blue = (b_ > 0.10) & (b_ > 1.5 * r_) & (b_ > 1.15 * g_)      # the royal-blue cloak
hot = (r_ > 0.35) & (r_ > 2.0 * b_) & (g_ > 0.08)            # forge-hot blade and ember cracks
stats['blue_verts'], stats['hot_verts'] = int(blue.sum()), int(hot.sum())

# ---- body rig ----
arm, LM = kr.build(body, cw, hot, blue)
Hh, z0, cs, ss = LM['Hh'], LM['z0'], LM['cs'], LM['side_sw']
SW, FR = LM['SW'], LM['FR']
stats['body_bones'] = len(arm.data.bones)
print('RIGGED', stats['body_bones'], round(time.time() - T0, 1))

# ---- the sword: blade + guard + grip + pommel, all on the sword bone ----
ax = LM['ax']
rax = np.hypot(cw[:, 0] - ax[0], cw[:, 1] - ax[1])
gz = None
for z in np.arange(z0 + 0.50 * Hh, LM["fist"].z - 0.07 * Hh, 0.005 * Hh):        # the guard: the widest slice above the blade
    m = (np.abs(cw[:, 2] - z) < 0.006 * Hh) & (rax < 0.12 * Hh) & ~blue
    if m.sum() and (gz is None or rax[m].max() > gz[1]):
        gz = (z, rax[m].max())
guard_z = float(gz[0])
fist_z = LM['fist'].z
sword = ~blue & (((rax < 0.075 * Hh) & (cw[:, 2] < guard_z - 0.012 * Hh)) |
                 ((rax < 0.105 * Hh) & (np.abs(cw[:, 2] - guard_z) < 0.03 * Hh)) |
                 ((rax < 0.028 * Hh) & (cw[:, 2] >= guard_z) & (cw[:, 2] < fist_z - 0.035 * Hh)) |
                 ((rax < 0.03 * Hh) & (cw[:, 2] > fist_z + 0.075 * Hh)))
# plus everything the distance weights already gave mostly to the sword bone (serrated edges, the dark back of the blade)
sgi = body.vertex_groups['sword'].index
for v in me.vertices:
    for ge in v.groups:
        if ge.group == sgi and ge.weight > 0.5 and not blue[v.index] and cw[v.index, 2] < fist_z - 0.03 * Hh:
            sword[v.index] = True
stats['sword_verts'] = int(sword.sum())
stats['guard_z'] = round(guard_z - z0, 3)
sg = body.vertex_groups['sword']
for g in body.vertex_groups:
    if g.name != 'sword':
        g.remove([int(i) for i in np.nonzero(sword)[0]])
sg.remove([int(i) for i in np.nonzero(~sword)[0]])
sg.add([int(i) for i in np.nonzero(sword)[0]], 1.0, 'REPLACE')
print('SWORD', stats['sword_verts'], 'guard', stats['guard_z'], round(time.time() - T0, 1))

# ---- cloak: blue, behind the body, below the shoulders -> K columns x N bones ----
TOPZ = LM['zs'] - 0.03 * Hh
armsegs = [(np.array(arm.data.bones[b].head_local), np.array(arm.data.bones[b].tail_local)) for b in
           [f'{n}.{sd}' for n in ('upper_arm', 'forearm', 'hand') for sd in 'LR']]
darm = np.min(np.stack([kr.seg_dist(cw, a, b) for a, b in armsegs], 1), 1)
legsegs = [(np.array(arm.data.bones[b].head_local), np.array(arm.data.bones[b].tail_local)) for b in ('thigh.L', 'shin.L', 'thigh.R', 'shin.R')]
dleg = np.min(np.stack([kr.seg_dist(cw, a, b) for a, b in legsegs], 1), 1)
cl = blue & (cw[:, 2] < TOPZ) & (cw[:, 0] < 0.04 * Hh) & (darm > 0.06 * Hh) & ((dleg > 0.06 * Hh) | (cw[:, 2] > z0 + 0.5 * Hh))   # blue bits on the sleeves stay with the arms
# the lining and the folded hem are not blue in the texture: grow the cloak into whatever touches it, away from the legs
from mathutils.kdtree import KDTree
dsw = np.hypot(cw[:, 0] - LM['ax'][0], cw[:, 1] - LM['ax'][1])
cand = ~cl & ~sword & (darm > 0.06 * Hh) & (cw[:, 2] < TOPZ - 0.04 * Hh) & (cw[:, 0] < 0.02 * Hh) & (dleg > 0.075 * Hh) & (dsw > 0.09 * Hh)
grown = 0
for _ in range(4):
    kd = KDTree(int(cl.sum()))
    for j, vi in enumerate(np.nonzero(cl)[0]):
        kd.insert(cw[vi], int(vi))
    kd.balance()
    add = [vi for vi in np.nonzero(cand)[0] if kd.find(cw[vi])[2] < 0.012 * Hh]
    if not add:
        break
    cl[add] = True
    cand[add] = False
    grown += len(add)
stats['cloak_grown_verts'] = grown
print('CLOAK grown by', grown, flush=True)
cp = cw[cl]
K, N = 6, 6
ylo, yhi = np.percentile(cp[:, 1], 3), np.percentile(cp[:, 1], 97)
hem = float(np.percentile(cp[:, 2], 1))
ycol = np.linspace(ylo + 0.03 * Hh, yhi - 0.03 * Hh, K)
zrow = np.linspace(TOPZ, hem + 0.01 * Hh, N + 1)
PTS = []
for k in range(K):
    row = []
    for i, z in enumerate(zrow):
        m = (np.abs(cp[:, 1] - ycol[k]) < 0.035 * Hh) & (np.abs(cp[:, 2] - z) < 0.04 * Hh)
        x = float(np.percentile(cp[m, 0], 30)) if m.sum() > 3 else (row[-1].x if row else float(np.percentile(cp[:, 0], 30)))
        row.append(Vector((x, ycol[k], z)))
    PTS.append(row)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
CNAMES = []
for k in range(K):
    parent = eb['chest']
    names = []
    for i in range(N):
        b = eb.new(f'cloak{k}_{i}')
        b.head, b.tail = PTS[k][i], PTS[k][i + 1]
        b.parent = parent
        b.use_connect = i > 0
        parent = b
        names.append(b.name)
    CNAMES.append(names)
bpy.ops.object.mode_set(mode='OBJECT')
ci = np.nonzero(cl)[0]
for vi in ci:
    for ge in list(me.vertices[int(vi)].groups):
        body.vertex_groups[ge.group].remove([int(vi)])
CG = [[body.vertex_groups.new(name=n) for n in row] for row in CNAMES]
chest_g = body.vertex_groups['chest']
for vi in ci:
    y, z = cw[vi, 1], cw[vi, 2]
    fk = np.clip(np.interp(y, ycol, np.arange(K)), 0, K - 1)
    k0 = int(min(math.floor(fk), K - 2))
    tk = fk - k0
    s = np.interp(-z, -zrow, np.arange(N + 1))              # 0 at the top, N at the hem
    for k, wk in ((k0, 1 - tk), (k0 + 1, tk)):
        if wk < 1e-3:
            continue
        for j in range(N):
            wj = max(0.0, 1.0 - abs(s - (j + 0.5)))
            if j == 0 and s < 0.5:
                wj = 0.5 + s
            if wj > 1e-3:
                CG[k][j].add([int(vi)], float(wk * wj), 'ADD')
    if s < 0.5:
        chest_g.add([int(vi)], float(0.5 - s), 'ADD')
# the mail skirt between the legs: blend the middle towards hips + both thighs so a step doesn't tear it down the centre
gi = {g.name: g.index for g in body.vertex_groups}
skirt = 0
for v in me.vertices:
    y, z = cw[v.index, 1], cw[v.index, 2]
    if cl[v.index] or sword[v.index] or not (z0 + 0.25 * Hh < z < z0 + 0.56 * Hh):
        continue
    a = max(0.0, 1.0 - abs(y - cs) / (0.07 * Hh))
    if a <= 0:
        continue
    cur = {body.vertex_groups[g.group].name: g.weight for g in v.groups}
    tot = sum(cur.values()) or 1.0
    tgt = {'hips': 0.5, 'thigh.L': 0.25, 'thigh.R': 0.25}
    for n in set(cur) | set(tgt):
        w = (1 - a) * cur.get(n, 0.0) / tot + a * tgt.get(n, 0.0)
        body.vertex_groups[n].add([v.index], w, 'REPLACE')
    skirt += 1
stats['skirt_blended'] = skirt
# normalise every vertex to a total weight of 1 (blender-skills rig_check flagged 1,954 cloak verts on the first pass)
fixed = 0
for v in me.vertices:
    tot = sum(g.weight for g in v.groups)
    if tot > 0 and abs(tot - 1.0) > 1e-3:
        for g in v.groups:
            g.weight /= tot
        fixed += 1
stats['weights_normalised'] = fixed
stats['cloak_verts'] = int(cl.sum())
stats['cloak_bones'] = K * N
stats['final_bones'] = len(arm.data.bones)
print('CLOAK', stats['cloak_verts'], K, N, round(time.time() - T0, 1))

# ---- clips: idle and a two-step overhead slash, keyed as world directions ----
ad = arm.animation_data_create()
V = Vector
REST_BLADE = (LM['ax'][0] - LM['fist'].x, LM['ax'][1] - LM['fist'].y, LM['blade_z0'] - LM['fist'].z)


def chest_frame(lean, yaw):
    l, y = math.radians(lean), math.radians(yaw)
    return (V((math.sin(l), 0, math.cos(l))), V((math.cos(y), math.sin(y), 0)), V((1, 0, 0)))


def pose(**kw):
    p = {}
    fr_arm = kw.pop('free', 'down')
    if fr_arm == 'down':
        p[f'upper_arm.{FR}'] = V((0.08, -ss * 0.33, -0.94))
        p[f'forearm.{FR}'] = V((0.30, -ss * 0.18, -0.94))
        p[f'hand.{FR}'] = V((0.30, -ss * 0.12, -0.95))
    elif fr_arm == 'balance':
        p[f'upper_arm.{FR}'] = V((0.45, -ss * 0.75, 0.15))
        p[f'forearm.{FR}'] = V((0.65, -ss * 0.6, 0.2))
        p[f'hand.{FR}'] = V((0.65, -ss * 0.6, 0.2))
    elif fr_arm == 'back':
        p[f'upper_arm.{FR}'] = V((-0.35, -ss * 0.55, -0.75))
        p[f'forearm.{FR}'] = V((-0.25, -ss * 0.45, -0.85))
        p[f'hand.{FR}'] = V((-0.25, -ss * 0.45, -0.85))
    for k, v in kw.items():
        p[k.replace('_SW', '.' + SW).replace('_FR', '.' + FR)] = v
    return p


def clip(name, keys, rng):
    act = bpy.data.actions.new(name)
    ad.action = act
    for f, spec, hl in keys:
        kr.key(arm, f, spec, hl)
    act.use_fake_user = True
    act.frame_range = rng
    return act


IDLE_A = pose(chest=chest_frame(0, 0), head=chest_frame(-3, 0))
IDLE_B = pose(chest=chest_frame(2, 3 * ss), head=chest_frame(-6, 14 * ss))
IDLE_C = pose(chest=chest_frame(1, -2 * ss), head=chest_frame(-4, -10 * ss))
cyc = [(1, IDLE_A, (0, 0, 0)), (40, IDLE_B, (0, 0, -0.004 * Hh)), (80, IDLE_A, (0, 0, 0)), (120, IDLE_C, (0, 0, -0.004 * Hh))]
clip('relax', [(f + 160 * r, sp, hl) for r in range(3) for f, sp, hl in cyc] + [(481, IDLE_A, (0, 0, 0))], (1, 300))

WIND = pose(free='balance',
            spine=chest_frame(-4, 12 * ss), chest=chest_frame(-8, 32 * ss), head=chest_frame(-6, -10 * ss),
            upper_arm_SW=V((-0.30, ss * 0.45, 0.84)), forearm_SW=V((-0.62, ss * 0.10, 0.78)), hand_SW=V((-0.62, ss * 0.10, 0.78)),
            sword=V((-0.55, -ss * 0.30, -0.78)),
            thigh_SW=V((-0.20, ss * 0.12, -0.97)), shin_SW=V((-0.32, ss * 0.06, -0.95)))
STRIKE = pose(free='back',
              spine=chest_frame(10, -10 * ss), chest=chest_frame(18, -26 * ss), head=chest_frame(6, -14 * ss),
              upper_arm_SW=V((0.85, ss * 0.22, 0.05)), forearm_SW=V((0.92, -ss * 0.05, -0.30)), hand_SW=V((0.90, -ss * 0.05, -0.40)),
              sword=V((0.72, -ss * 0.30, -0.62)),
              thigh_FR=V((0.42, -ss * 0.10, -0.90)), shin_FR=V((0.02, -ss * 0.05, -1.0)),
              thigh_SW=V((-0.32, ss * 0.12, -0.94)), shin_SW=V((-0.52, ss * 0.08, -0.85)))
FOLLOW = pose(free='back',
              spine=chest_frame(12, -14 * ss), chest=chest_frame(20, -32 * ss), head=chest_frame(8, -16 * ss),
              upper_arm_SW=V((0.80, -ss * 0.05, -0.25)), forearm_SW=V((0.75, -ss * 0.35, -0.50)), hand_SW=V((0.70, -ss * 0.40, -0.55)),
              sword=V((0.45, -ss * 0.55, -0.70)),
              thigh_FR=V((0.42, -ss * 0.10, -0.90)), shin_FR=V((0.02, -ss * 0.05, -1.0)),
              thigh_SW=V((-0.32, ss * 0.12, -0.94)), shin_SW=V((-0.52, ss * 0.08, -0.85)))
low = (0.05 * Hh, 0, -0.035 * Hh)
clip('swing', [
    (1, IDLE_A, (0, 0, 0)),
    (18, WIND, (-0.02 * Hh, 0, -0.01 * Hh)),
    (24, WIND, (-0.025 * Hh, 0, -0.012 * Hh)),
    (31, STRIKE, low),
    (46, FOLLOW, low),
    (60, FOLLOW, low),
    (90, IDLE_A, (0, 0, 0)),
], (1, 90))
print('MOTIONS', [a.name for a in bpy.data.actions], round(time.time() - T0, 1))

# ---- verlet cloak: anchored on the animated chest, gravity, columns tied sideways, body + legs + floor collide ----
G = Vector((0, 0, -9.8 / 1.9 * Hh / 900.0))       # a 1.9 m knight at 30 fps
FLOOR = z0 + 0.006 * Hh
chest_b = arm.data.bones['chest']
chest_inv = chest_b.matrix_local.inverted()
REST = [[p.copy() for p in row] for row in PTS]
vlen = [[(REST[k][i + 1] - REST[k][i]).length for i in range(N)] for k in range(K)]
hlen = [[(REST[k + 1][i] - REST[k][i]).length for i in range(N + 1)] for k in range(K - 1)]
# body ellipse around the torso axis (relative to the hips), sized so the rest cloak sits just outside
RS, RF = 0.16 * Hh, 0.10 * Hh
LEGR = 0.055 * Hh
WIND_ON = os.environ.get('WIND', '1') == '1'


def body_axis():
    hm = arm.matrix_world @ arm.pose.bones['hips'].matrix
    return hm.translation, (hm.to_3x3() @ Vector((0, 0, 1))).normalized()


def sim(action, f0, f1, pre=60):
    arm.animation_data.action = action
    P = prev = None
    keys = []
    for f in range(f0 - pre, f1 + 1):
        sc.frame_set(min(max(f, f0), int(action.frame_range[1])))
        cm = arm.matrix_world @ arm.pose.bones['chest'].matrix @ chest_inv
        anchors = [cm @ REST[k][0] for k in range(K)]
        legs = []
        for sd in 'RL':
            for bn in (f'thigh.{sd}', f'shin.{sd}'):
                pb = arm.pose.bones[bn]
                legs.append((arm.matrix_world @ pb.head, arm.matrix_world @ pb.tail))
        hip_p = arm.matrix_world @ arm.pose.bones['hips'].head
        fwd = (cm.to_3x3() @ Vector((1, 0, 0)))
        fwd.z = 0
        fwd.normalize()
        side = Vector((-fwd.y, fwd.x, 0))
        if P is None:
            P = [[cm @ p for p in REST[k]] for k in range(K)]
            prev = [[p.copy() for p in row] for row in P]
        t = f
        for k in range(K):
            P[k][0] = anchors[k]
            for i in range(1, N + 1):
                v = (P[k][i] - prev[k][i]) * 0.988
                prev[k][i] = P[k][i].copy()
                wnd = Vector()
                if WIND_ON:
                    s = i / N
                    wnd = (-fwd * (0.00045 * (1.0 + 0.7 * math.sin(t * 0.071 + k * 0.9))) + side * 0.00018 * math.sin(t * 0.053 + k * 1.7)) * Hh * s
                P[k][i] = P[k][i] + v + G + wnd
        for _ in range(14):
            for k in range(K):                       # vertical links (top one is pinned)
                for i in range(N):
                    a, b = P[k][i], P[k][i + 1]
                    dv = b - a
                    dl = dv.length or 1e-6
                    corr = dv * (1 - vlen[k][i] / dl)
                    if i == 0:
                        P[k][i + 1] = b - corr
                    else:
                        P[k][i] = a + corr * 0.5
                        P[k][i + 1] = b - corr * 0.5
            for k in range(K - 1):                   # sideways ties between columns (cloth-like, a bit stretchy)
                for i in range(1, N + 1):
                    a, b = P[k][i], P[k + 1][i]
                    dv = b - a
                    dl = dv.length or 1e-6
                    if dl > hlen[k][i] * 1.05 or dl < hlen[k][i] * 0.6:
                        tgt = min(max(dl, hlen[k][i] * 0.6), hlen[k][i] * 1.05)
                        corr = dv * (1 - tgt / dl) * 0.5
                        P[k][i] = a + corr
                        P[k + 1][i] = b - corr
            for k in range(K):
                for i in range(1, N + 1):
                    q = P[k][i]
                    if q.z < FLOOR:
                        q.z = FLOOR
                        prev[k][i].z = FLOOR
                    # torso ellipse (in the chest's yaw frame)
                    if q.z > z0 + 0.42 * Hh:
                        rel = q - hip_p
                        a_s, a_f = rel.dot(side), rel.dot(fwd)
                        r = math.hypot(a_s / RS, a_f / RF)
                        if 1e-6 < r < 1.0:
                            P[k][i] = q + (side * a_s + fwd * a_f) * (1.0 / r - 1.0)
                            q = P[k][i]
                    for a, b in legs:                # legs as capsules
                        ab = b - a
                        tt = max(0.0, min(1.0, (q - a).dot(ab) / max(ab.length_squared, 1e-9)))
                        c = a + ab * tt
                        d = q - c
                        dl = d.length
                        if 1e-6 < dl < LEGR:
                            P[k][i] = c + d * (LEGR / dl)
                            q = P[k][i]
        if f >= f0:
            keys.append((f, [[p.copy() for p in row] for row in P]))
    return keys


EMP = []
for k in range(K):
    row = []
    for i, nme in enumerate(CNAMES[k]):
        e = bpy.data.objects.new(f'cloak_target_{k}_{i + 1:02d}', None)
        sc.collection.objects.link(e)
        e.parent = arm
        c = arm.pose.bones[nme].constraints.new('DAMPED_TRACK')
        c.target = e
        c.track_axis = 'TRACK_Y'
        row.append(e)
    EMP.append(row)
stats['build_s_before_bake'] = round(time.time() - T0, 1)
sc.render.fps = 30
for act in [a for a in bpy.data.actions]:
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    keys = sim(act, f0, f1 + 60)
    for k in range(K):
        for i, e in enumerate(EMP[k]):
            e.animation_data_create()
            ea = bpy.data.actions.new(f'cloak_{act.name}_{k}_{i + 1:02d}')
            e.animation_data.action = ea
            for f, P in keys:
                e.location = P[k][i + 1]
                e.keyframe_insert('location', frame=f)
            ea.use_fake_user = True
    act.use_fake_user = True
    print('BAKED', act.name, round(time.time() - T0, 1))
arm.animation_data.action = bpy.data.actions['relax']
stats['build_s'] = round(time.time() - T0, 1)
json.dump(stats, open(OUT_STATS, 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('STATS', json.dumps(stats))
