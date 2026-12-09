# plague alchemist: tripo glb -> game-ready character, claude's own rig, two chains on spring physics.  Written by Claude (Opus 5.5).
# blender -b --factory-startup -P build.py -- <raw.glb> <out.blend> <stats.json> [target_tris]
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector

sys.stdout.reconfigure(line_buffering=True)
argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT_BLEND, OUT_STATS = argv[0], argv[1], argv[2]
TARGET_TRIS = int(argv[3]) if len(argv) > 3 else 60000
stats = {}
T0 = time.time()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autorig  # noqa: E402

# ---- import ----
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


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


stats['tripo_tris'] = tris(body)
stats['tripo_verts'] = len(body.data.vertices)
print('IMPORTED', stats, round(time.time() - T0, 1))

# ---- weld split vertices (texture seams) ----
bm = bmesh.new()
bm.from_mesh(body.data)
before = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
stats['welded_verts'] = before - len(bm.verts)
bm.to_mesh(body.data)
bm.free()

# ---- decimate before skinning ----
bpy.context.view_layer.objects.active = body
body.select_set(True)
dec = body.modifiers.new('DECIMATE', 'DECIMATE')
dec.ratio = min(1.0, TARGET_TRIS / max(1, tris(body)))
bpy.ops.object.modifier_apply(modifier='DECIMATE')
stats['final_tris'] = tris(body)
stats['final_verts'] = len(body.data.vertices)
print('DECIMATED', stats['final_tris'], round(time.time() - T0, 1))

# ---- body rig ----
arm, LM = autorig.build(body)
stats['body_bones'] = len(arm.data.bones)
print('RIGGED', stats['body_bones'], round(time.time() - T0, 1))

me = body.data
nv = len(me.vertices)
co = np.empty(nv * 3, np.float32)
me.vertices.foreach_get('co', co)
cw = co.reshape(-1, 3)   # body has identity transform under the armature
S, F, z0, Hh, cs, zs = LM['S'], LM['F'], LM['z0'], LM['Hh'], LM['cs'], LM['zs']

# ---- find what hangs from the hands: everything below the arm line and outside the coat ----
reach = min(LM['tipR'] - cs, cs - LM['tipL'])
hang = (np.abs(cw[:, S] - cs) > 0.55 * reach) & (cw[:, 2] < zs - 0.045 * Hh)
# colour per vertex from the base colour texture: brass (chains, lantern frame) or green glass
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
acc = np.zeros((nv, 3), np.float32)
cnt = np.zeros(nv, np.float32)
np.add.at(acc, lv, col)
np.add.at(cnt, lv, 1)
vc = acc / np.maximum(cnt, 1)[:, None]
r_, g_, b_ = vc[:, 0], vc[:, 1], vc[:, 2]
brass = (r_ > 0.18) & (r_ > 1.6 * b_) & (g_ > 1.15 * b_)
glass = (g_ > r_ * 1.1) & (g_ > b_ * 1.05) & (g_ > 0.15)
# keep only the connected pieces of the hanging set that are mostly brass / glass (drops coat tatters)
ed = np.empty(len(me.edges) * 2, np.int32)
me.edges.foreach_get('vertices', ed)
ed = ed.reshape(-1, 2)
ed = ed[hang[ed[:, 0]] & hang[ed[:, 1]]]
par = np.arange(nv)


def root(i):
    while par[i] != i:
        par[i] = par[par[i]]
        i = par[i]
    return i


for a_, b2 in ed:
    ra, rb = root(a_), root(b2)
    if ra != rb:
        par[ra] = rb
hv = np.nonzero(hang)[0]
roots = np.array([root(i) for i in hv])
keep = np.zeros(nv, bool)
dropped = 0
for rt in np.unique(roots):
    mem = hv[roots == rt]
    frac = (brass[mem] | glass[mem]).mean()
    if frac >= 0.35 or (len(mem) <= 6 and frac > 0):
        keep[mem] = True
    else:
        dropped += len(mem)
stats['hang_dropped_not_brass'] = int(dropped)
print('HANG colour filter: kept', int(keep.sum()), 'dropped', dropped, flush=True)
hang = keep
CH = []
for side, sg in (('R', 1 if LM['tipR'] > cs else -1), ('L', -1 if LM['tipR'] > cs else 1)):
    vk = np.nonzero(hang & (np.sign(cw[:, S] - cs) == sg))[0]
    if len(vk) < 50:
        continue
    p = cw[vk]
    # width per height slice: thin = chain, wide = lantern
    zz = p[:, 2]
    nb = 60
    edges = np.linspace(zz.min(), zz.max() + 1e-6, nb + 1)
    wid = np.zeros(nb)
    for i in range(nb):
        m = (zz >= edges[i]) & (zz < edges[i + 1])
        if m.sum() > 3:
            wid[i] = max(np.ptp(p[m, S]), np.ptp(p[m, F]))
    chain_w = float(np.median(wid[nb // 2:][wid[nb // 2:] > 0])) if (wid[nb // 2:] > 0).any() else 0.0
    wide = np.nonzero(wid > 2.6 * max(chain_w, 1e-4))[0]
    lantern_top = float(edges[wide.max() + 1]) if len(wide) and wide.max() < nb * 0.75 else None
    CH.append(dict(side=side, vk=vk, top_z=float(zz.max()), bot_z=float(zz.min()), lantern_top=lantern_top, chain_w=chain_w))
    print('HANG', side, len(vk), 'z', round(zz.min() - z0, 3), round(zz.max() - z0, 3), 'chain_w', round(chain_w, 4), 'lantern_top', None if lantern_top is None else round(lantern_top - z0, 3), flush=True)
lan = [c for c in CH if c['lantern_top'] is not None]
lside = lan[0]['side'] if lan else 'R'
for c in CH:
    if c['side'] != lside:
        c['lantern_top'] = None
stats['lantern_side'] = lside
stats['hang_verts'] = {c['side']: int(len(c['vk'])) for c in CH}

# ---- clips ----
acts = autorig.motions(arm, LM, lside)
print('MOTIONS', list(acts), round(time.time() - T0, 1))

# ---- chain bones: from the fist down; the lantern is one rigid bone at the end ----
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
CHAINS = []
for c in CH:
    vk = c['vk']
    p = cw[vk]
    hand = f'hand.{c["side"]}'
    top = p[p[:, 2] > c['top_z'] - 0.03 * Hh].mean(0)
    if c['lantern_top'] is not None:
        lt = c['lantern_top']
        chain_bot = p[np.abs(p[:, 2] - lt) < 0.02 * Hh].mean(0)
        lbot = p[p[:, 2] < c['bot_z'] + 0.02 * Hh].mean(0)
        n_chain = 5
        pts = [Vector(top + (chain_bot - top) * i / n_chain) for i in range(n_chain + 1)] + [Vector(lbot)]
    else:
        bot = p[p[:, 2] < c['bot_z'] + 0.02 * Hh].mean(0)
        n_chain = 7
        pts = [Vector(top + (bot - top) * i / n_chain) for i in range(n_chain + 1)]
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    parent = eb[hand]
    names = []
    for i in range(len(pts) - 1):
        b = eb.new(f'chain{c["side"]}_{i:02d}' if not (c['lantern_top'] is not None and i == len(pts) - 2) else 'lantern')
        b.head, b.tail = pts[i], pts[i + 1]
        b.parent = parent
        b.use_connect = i > 0
        parent = b
        names.append(b.name)
    bpy.ops.object.mode_set(mode='OBJECT')
    # weights: replace whatever the body rig gave these verts
    for vi in vk:
        for ge in list(me.vertices[int(vi)].groups):
            body.vertex_groups[ge.group].remove([int(vi)])
    groups = [body.vertex_groups.new(name=n) for n in names]
    hg = body.vertex_groups.get(hand)
    for vi in vk:
        q = Vector(cw[vi])
        if c['lantern_top'] is not None and q.z < c['lantern_top'] - 0.004 * Hh:
            groups[-1].add([int(vi)], 1.0, 'REPLACE')
            continue
        # nearest chain segment
        best, bi, bt = 1e9, 0, 0.0
        for i in range(n_chain):
            a, b = pts[i], pts[i + 1]
            ab = b - a
            t = max(0.0, min(1.0, (q - a).dot(ab) / max(ab.length_squared, 1e-9)))
            d = (q - (a + ab * t)).length
            if d < best:
                best, bi, bt = d, i, t
        w = 1.0
        if bi == 0 and bt < 0.35:          # the links inside the fist stay with the hand
            w = bt / 0.35
            hg.add([int(vi)], 1.0 - w, 'REPLACE')
        if w > 0.001:
            groups[bi].add([int(vi)], w, 'REPLACE')
    CHAINS.append(dict(side=c['side'], names=names, pts=pts, hand=hand, lantern=c['lantern_top'] is not None))
    print('CHAIN', c['side'], names, round(time.time() - T0, 1))
stats['chain_bones'] = {c['side']: len(c['names']) for c in CHAINS}
stats['final_bones'] = len(arm.data.bones)

# ---- spring physics: verlet particles hanging from the animated hand, gravity, floor, coat ----
FLOOR = z0 + 0.004 * Hh
G = Vector((0, 0, -9.8 / 1.75 * Hh / 900.0))   # 1.75 m tall character, 30 fps
COAT = (0.20 * Hh, 0.13 * Hh)                  # ellipse radii (span, forward) the chains cannot pass through
HIPZ = z0 + 0.62 * Hh


def sim_chain(ch, action, f0, f1, pre=60):
    arm.animation_data.action = action
    pts = ch['pts']
    n = len(pts)
    rest = [(pts[i + 1] - pts[i]).length for i in range(n - 1)]
    hb = arm.data.bones[ch['hand']]
    inv = hb.matrix_local.inverted()
    damp = [1.0] + [0.985 if (ch['lantern'] and i == n - 1) else 0.97 for i in range(1, n)]
    P = prev = None
    keys = []
    for f in range(f0 - pre, f1 + 1):
        sc.frame_set(min(max(f, f0), int(action.frame_range[1])))
        hm = arm.matrix_world @ arm.pose.bones[ch['hand']].matrix @ inv
        anchor = hm @ pts[0]
        if P is None:
            P = [anchor + (p - pts[0]) for p in pts]
            prev = [p.copy() for p in P]
        P[0] = anchor
        for i in range(1, n):
            v = (P[i] - prev[i]) * damp[i]
            prev[i] = P[i].copy()
            P[i] = P[i] + v + G
        for _ in range(12):
            for i in range(n - 1):
                a, b = P[i], P[i + 1]
                dv = b - a
                dl = dv.length or 1e-6
                corr = dv * (1 - rest[i] / dl)
                if i == 0:
                    P[i + 1] = b - corr
                else:
                    P[i] = a + corr * 0.5
                    P[i + 1] = b - corr * 0.5
            for i in range(1, n):
                q = P[i]
                if q.z < FLOOR:                  # floor: stop, drag with friction
                    q.z = FLOOR
                    prev[i].x += (q.x - prev[i].x) * 0.5
                    prev[i].y += (q.y - prev[i].y) * 0.5
                    prev[i].z = FLOOR
                if q.z < HIPZ:                   # coat: push out of an ellipse around the body axis
                    axis = [0.0, 0.0, q.z]
                    axis[S], axis[F] = cs, LM['cf']
                    rel = q - Vector(axis)
                    sx, fx = rel[S] / COAT[0], rel[F] / COAT[1]
                    r = math.hypot(sx, fx)
                    if 1e-6 < r < 1.0:
                        k = 1.0 / r
                        q[S] = q[S] + rel[S] * (k - 1)
                        q[F] = q[F] + rel[F] * (k - 1)
        if f >= f0:
            keys.append((f, [p.copy() for p in P]))
    return keys


EMPTIES = []
for k, ch in enumerate(CHAINS):
    row = []
    for i, nme in enumerate(ch['names']):
        e = bpy.data.objects.new(f'chain_target_{ch["side"]}_{i + 1:02d}', None)
        sc.collection.objects.link(e)
        e.parent = arm                       # moves with the armature object (placement, turning to camera)
        c = arm.pose.bones[nme].constraints.new('DAMPED_TRACK')
        c.target = e
        c.track_axis = 'TRACK_Y'
        row.append(e)
    EMPTIES.append(row)

stats['build_s_before_bake'] = round(time.time() - T0, 1)
sc.render.fps = 30
for act in [a for a in bpy.data.actions]:
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    for k, ch in enumerate(CHAINS):
        keys = sim_chain(ch, act, f0, f1 + 60)
        for i, e in enumerate(EMPTIES[k]):
            e.animation_data_create()
            ea = bpy.data.actions.new(f'chain_{act.name}_{ch["side"]}_{i + 1:02d}')
            e.animation_data.action = ea
            for f, P in keys:
                e.location = P[i + 1]
                e.keyframe_insert('location', frame=f)
            ea.use_fake_user = True
    act.use_fake_user = True
    print('BAKED', act.name, round(time.time() - T0, 1))
stats['build_s'] = round(time.time() - T0, 1)
json.dump(stats, open(OUT_STATS, 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('STATS', json.dumps(stats))
