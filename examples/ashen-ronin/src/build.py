# ashen ronin: tripo rigged glb -> game-ready character + scarf rig + scene.  Written by Claude (Opus 5.5).
# blender -b --factory-startup -P build.py -- <rigged_anim.glb> <out.blend> <stats.json>
import bpy, bmesh, sys, json, math, time
import numpy as np
from mathutils import Vector, Matrix

sys.stdout.reconfigure(line_buffering=True)
argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT_BLEND, OUT_STATS = argv[0], argv[1], argv[2]
TARGET_TRIS = int(argv[3]) if len(argv) > 3 else 60000
stats = {}
T0 = time.time()

# ---- import ----
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
arm = next((o for o in sc.objects if o.type == 'ARMATURE'), None)
body = max((o for o in sc.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in list(sc.objects):
    if o.type == 'MESH' and o is not body:
        bpy.data.objects.remove(o)


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


stats['tripo_tris'] = tris(body)
stats['tripo_verts'] = len(body.data.vertices)
stats['tripo_bones'] = len(arm.data.bones) if arm else 0
stats['actions'] = {a.name: list(a.frame_range) for a in bpy.data.actions}
print('IMPORTED', stats)

print('T weld start', round(time.time() - T0, 1))
# ---- weld: merge split vertices from texture seams ----
bpy.context.view_layer.objects.active = body
body.select_set(True)
bm = bmesh.new()
bm.from_mesh(body.data)
before = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
stats['welded_verts'] = before - len(bm.verts)
bm.to_mesh(body.data)
bm.free()

# ---- decimate before the armature modifier, so skin weights carry over ----
ratio = min(1.0, TARGET_TRIS / max(1, tris(body)))
dec = body.modifiers.new('DECIMATE', 'DECIMATE')
dec.ratio = ratio
while body.modifiers[0].name != 'DECIMATE':
    bpy.ops.object.modifier_move_up(modifier='DECIMATE')
body.select_set(True)
bpy.ops.object.modifier_apply(modifier='DECIMATE')
stats['final_tris'] = tris(body)
stats['final_verts'] = len(body.data.vertices)
print('DECIMATED', stats['final_tris'], round(time.time() - T0, 1))
if arm is None:
    sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
    import autorig
    _mw = body.matrix_world.copy()
    body.parent = None
    body.matrix_world = _mw
    arm, LM = autorig.build(body)
    autorig.motions(arm, LM)
    stats['rig'] = 'claude'
    stats['body_bones'] = len(arm.data.bones)
    print('RIGGED', len(arm.data.bones), round(time.time() - T0, 1))

print('T scarf start', round(time.time() - T0, 1))
# ---- scarf: find the crimson cloth in the base colour texture ----
mat = body.material_slots[0].material
img = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links))
W, H = img.size
px = np.empty(W * H * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(H, W, 4)
me = body.data
uv = np.empty(len(me.loops) * 2, np.float32)
me.uv_layers.active.data.foreach_get('uv', uv)
uv = uv.reshape(-1, 2)
lv = np.empty(len(me.loops), np.int32)
me.loops.foreach_get('vertex_index', lv)
xs = np.clip((uv[:, 0] % 1.0) * (W - 1), 0, W - 1).astype(int)
ys = np.clip((uv[:, 1] % 1.0) * (H - 1), 0, H - 1).astype(int)
col = px[ys, xs, :3]
nv = len(me.vertices)
acc = np.zeros((nv, 3), np.float32)
cnt = np.zeros(nv, np.float32)
np.add.at(acc, lv, col)
np.add.at(cnt, lv, 1)
vc = acc / np.maximum(cnt, 1)[:, None]
r, g, b = vc[:, 0], vc[:, 1], vc[:, 2]
red = (r > 0.30) & (r > 2.0 * g) & (r > 2.0 * b)
co = np.empty(nv * 3, np.float32)
me.vertices.foreach_get('co', co)
co = co.reshape(-1, 3)
mw = np.array(body.matrix_world)
cow = co @ mw[:3, :3].T + mw[:3, 3]
stats['red_verts'] = int(red.sum())

# bones by name
bn = [b.name for b in arm.data.bones]


def find(*keys, exclude=()):
    for k in keys:
        for n in bn:
            ln = n.lower()
            if k in ln and not any(e in ln for e in exclude):
                return n
    return None


NECK = find('neck')
CHEST = find('spine2', 'chest', 'spine1', 'spine', exclude=('neck',))
HIPS = find('hips', 'pelvis', 'root')
stats['bone_neck'], stats['bone_chest'], stats['bone_hips'] = NECK, CHEST, HIPS
neck_z = (arm.matrix_world @ arm.data.bones[NECK].head_local).z
hips_z = (arm.matrix_world @ arm.data.bones[HIPS].head_local).z
zmin, zmax = cow[:, 2].min(), cow[:, 2].max()
height = zmax - zmin
# tails = red cloth below the collar and above the belt (the red strips on the hips are armour, not scarf)
tail = red & (cow[:, 2] < neck_z - 0.03 * height) & (cow[:, 2] > hips_z + 0.02 * height)
# two tails (front, back): 2-means on the horizontal position
hp = cow[tail][:, :2]
c = np.array([hp[hp[:, 0].argmin()], hp[hp[:, 0].argmax()]], np.float32)
for _ in range(20):
    lab = np.argmin(((hp[:, None, :] - c[None]) ** 2).sum(-1), 1)
    c = np.array([hp[lab == k].mean(0) if (lab == k).any() else c[k] for k in range(2)])
tail_idx = np.nonzero(tail)[0]
stats['scarf_tail_verts'] = [int((lab == k).sum()) for k in range(2)]
print('SCARF', stats['red_verts'], stats['scarf_tail_verts'])

# ---- scarf chains: N bones per tail, from the collar down ----
N_CHAIN = 4
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
CHAINS = []
for k in range(2):
    vk = tail_idx[lab == k]
    if len(vk) < 30:
        continue
    tp = cow[vk]
    top = tp[tp[:, 2] > np.percentile(tp[:, 2], 93)].mean(0)
    bot = tp[tp[:, 2] < np.percentile(tp[:, 2], 4)].mean(0)
    pts = [Vector(top + (bot - top) * i / N_CHAIN) for i in range(N_CHAIN + 1)]
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    imw = arm.matrix_world.inverted()
    parent = eb[CHEST]
    names = []
    for i in range(N_CHAIN):
        b = eb.new(f'scarf{k}_{i:02d}')
        b.head = imw @ pts[i]
        b.tail = imw @ pts[i + 1]
        b.parent = parent
        b.use_connect = i > 0
        b.use_deform = True
        parent = b
        names.append(b.name)
    bpy.ops.object.mode_set(mode='OBJECT')
    # weights: tail verts follow the chain, fading in below the collar
    d = bot - top
    L2 = float(d @ d)
    tproj = np.clip(((cow[vk] - top) @ d) / L2, 0, 0.9999)
    idx = (tproj * N_CHAIN).astype(int)
    fade = np.clip(tproj / 0.25, 0, 1)
    cg = [body.vertex_groups.get(n) or body.vertex_groups.new(name=n) for n in names]
    for vi, w, ci in zip(vk, fade, idx):
        if w < 0.001:
            continue
        v = me.vertices[int(vi)]
        for ge in v.groups:
            ge.weight *= (1 - float(w))
        cg[ci].add([int(vi)], float(w), 'REPLACE')
    CHAINS.append((names, pts))
stats['scarf_bones'] = sum(len(n) for n, _ in CHAINS)
stats['final_bones'] = len(arm.data.bones)


# ---- scarf physics: verlet chain driven by the animated chest, baked into empties ----
def bake_chain(pts, action, f0, f1):
    arm.animation_data.action = action
    n = len(pts)
    rest_len = [(pts[i + 1] - pts[i]).length for i in range(n - 1)]
    inv = arm.data.bones[CHEST].matrix_local.inverted()
    P = prev = None
    keys = []
    for f in range(f0, f1 + 1):
        sc.frame_set(min(f, int(action.frame_range[1])))
        cm = arm.matrix_world @ arm.pose.bones[CHEST].matrix @ inv @ arm.matrix_world.inverted()
        anchor = [cm @ p for p in pts]
        if P is None:
            P = [a.copy() for a in anchor]
            prev = [a.copy() for a in anchor]
        P[0] = anchor[0]
        for i in range(1, n):
            v = (P[i] - prev[i]) * 0.90
            prev[i] = P[i].copy()
            pull = (anchor[i] - P[i]) * (0.06 + 0.03 * (n - i))
            wind = Vector((0.0007 * math.sin(f * 0.21 + i * 0.7) * i, 0.0005 * math.sin(f * 0.13 + i) * i, 0.0))
            P[i] = P[i] + v + pull + Vector((0, 0, -0.0012)) + wind * height
        for _ in range(4):
            for i in range(n - 1):
                a, b = P[i], P[i + 1]
                dv = b - a
                dl = dv.length or 1e-6
                corr = dv * (1 - rest_len[i] / dl)
                if i == 0:
                    P[i + 1] = b - corr
                else:
                    P[i] = a + corr * 0.5
                    P[i + 1] = b - corr * 0.5
        keys.append((f, [p.copy() for p in P]))
    return keys


print('T chains done', round(time.time() - T0, 1))
EMPTIES = []
for k, (names, pts) in enumerate(CHAINS):
    row = []
    for i, nme in enumerate(names):
        e = bpy.data.objects.new(f'scarf_target_{k}_{i + 1:02d}', None)
        sc.collection.objects.link(e)
        c = arm.pose.bones[nme].constraints.new('DAMPED_TRACK')
        c.target = e
        c.track_axis = 'TRACK_Y'
        row.append(e)
    EMPTIES.append(row)

# ---- save state for render.py ----
stats['build_s'] = round(time.time() - T0, 1)
sc.render.fps = 30
body_actions = [a for a in bpy.data.actions]
for act in body_actions:
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    for k, (names, pts) in enumerate(CHAINS):
        keys = bake_chain(pts, act, f0, f1 + 45)
        for i, e in enumerate(EMPTIES[k]):
            e.animation_data_create()
            ea = bpy.data.actions.new(f'scarf_{act.name}_{k}_{i + 1:02d}')
            e.animation_data.action = ea
            for f, P in keys:
                e.location = P[i + 1]
                e.keyframe_insert('location', frame=f)
            ea.use_fake_user = True
    act.use_fake_user = True
print('BAKED', len(bpy.data.actions))
json.dump(stats, open(OUT_STATS, 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('STATS', json.dumps(stats))
