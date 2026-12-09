# plague alchemist: shots from alchemist.blend.  Written by Claude (Opus 5.5).
# blender -b alchemist.blend -P render.py -- <outdir> <shot> [f_from f_to]
#   shots: turn (idle + 360 orbit), xray (wire + bones, orbit continues), slash, walk, raw (tripo mesh, clay + wire, cycles)
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT = os.path.abspath(argv[0]), argv[1]
FR = (int(argv[2]), int(argv[3])) if len(argv) > 3 else None
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
W, H = 1280, 720
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, int(os.environ.get('PCT', '100'))
sc.render.fps = 30
sc.render.image_settings.file_format = 'PNG'
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
body = next(o for o in sc.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers))
FACE = float(os.environ.get('FACE', '0'))  # yaw (deg) that turns the character towards -Y

# ---- character placement: feet on the floor, facing the camera ----
arm.rotation_euler.z += math.radians(FACE)
bpy.context.view_layer.update()
pts = [body.matrix_world @ Vector(c) for c in body.bound_box]
zmin = min(p.z for p in pts)
HGT = max(p.z for p in pts) - zmin
arm.location.z -= zmin
bpy.context.view_layer.update()
CEN = Vector((arm.location.x, arm.location.y, HGT * 0.52))

# ---- world: near-black studio with a cold haze ----
world = bpy.data.worlds.new('STUDIO')
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.006, 0.007, 0.010, 1)
bg.inputs[1].default_value = 1.0
sc.world = world

# floor: dark glossy disc, fades into the background
bpy.ops.mesh.primitive_circle_add(vertices=96, radius=HGT * 3, fill_type='NGON', location=(CEN.x, CEN.y, 0))
floor = bpy.context.active_object
fm = bpy.data.materials.new('FLOOR')
fm.use_nodes = True
nt = fm.node_tree
bsdf = nt.nodes['Principled BSDF']
bsdf.inputs['Base Color'].default_value = (0.0015, 0.0016, 0.0018, 1)
bsdf.inputs['Roughness'].default_value = 0.42
floor.data.materials.append(fm)


def light(name, kind, loc, energy, color, size=1.0, spot=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    if kind == 'SPOT':
        ld.spot_size = math.radians(spot or 40)
        ld.spot_blend = 0.6
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = CEN + Vector(loc) * HGT
    lo.rotation_euler = (CEN - lo.location).to_track_quat('-Z', 'Y').to_euler()
    return lo


light('KEY', 'AREA', (-1.3, -1.6, 1.4), 135 * HGT * HGT, (1.0, 0.86, 0.72), size=0.9 * HGT)
light('RIM_GREEN', 'AREA', (1.6, 1.3, 1.6), 240 * HGT * HGT, (0.40, 1.0, 0.50), size=0.6 * HGT)
light('RIM_BLUE', 'AREA', (-1.5, 1.5, 1.5), 240 * HGT * HGT, (0.35, 0.55, 1.0), size=0.6 * HGT)
light('FILL', 'AREA', (1.4, -1.8, 1.1), 35 * HGT * HGT, (0.7, 0.8, 1.0), size=1.5 * HGT)
light('TOP', 'SPOT', (0, -0.2, 2.6), 260 * HGT * HGT, (1.0, 0.95, 0.9), spot=30)


# ---- lantern: the green glass glows and lights the coat ----
GLOW = float(os.environ.get('GLOW', '1'))
for slot in body.material_slots:
    m = slot.material
    if not m or not m.use_nodes:
        continue
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    tex = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links)), None)
    if not bsdf or not tex:
        continue
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(tex.outputs[0], sep.inputs[0])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    nt.links.new(sep.outputs[0], mx.inputs[0]); nt.links.new(sep.outputs[2], mx.inputs[1])
    sub = nt.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'
    nt.links.new(sep.outputs[1], sub.inputs[0]); nt.links.new(mx.outputs[0], sub.inputs[1])
    rmp = nt.nodes.new('ShaderNodeMapRange')
    rmp.inputs['From Min'].default_value = 0.10
    rmp.inputs['From Max'].default_value = 0.30
    rmp.inputs['To Max'].default_value = 6.0 * GLOW
    nt.links.new(sub.outputs[0], rmp.inputs['Value'])
    nt.links.new(tex.outputs[0], bsdf.inputs['Emission Color'])
    nt.links.new(rmp.outputs[0], bsdf.inputs['Emission Strength'])
if 'lantern' in arm.data.bones:
    ld = bpy.data.lights.new('LANTERN', 'POINT')
    ld.energy = float(os.environ.get('LANTERN_W', '22')) * GLOW * HGT * HGT
    ld.color = (0.35, 1.0, 0.45)
    ld.shadow_soft_size = 0.02 * HGT
    lo = bpy.data.objects.new('LANTERN', ld)
    sc.collection.objects.link(lo)
    lo.parent = arm
    lo.parent_type = 'BONE'
    lo.parent_bone = 'lantern'
    lo.matrix_parent_inverse.identity()
    lo.location = (0, -arm.data.bones['lantern'].length * 0.45, 0)

# ---- engine ----
sc.render.engine = 'BLENDER_EEVEE'
ee = sc.eevee
for k, v in (('taa_render_samples', int(os.environ.get('SAMPLES', '24'))), ('use_shadows', True), ('use_raytracing', True)):
    if hasattr(ee, k):
        setattr(ee, k, v)
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Punchy'
except Exception:
    pass

# ---- camera ----
cd = bpy.data.cameras.new('CAM')
cam = bpy.data.objects.new('CAM', cd)
sc.collection.objects.link(cam)
sc.camera = cam
cd.lens = 50
cd.sensor_width = 36
cd.dof.use_dof = True
cd.dof.aperture_fstop = 2.8


def place(az, el, dist_k, look_z=0.52, lens=50, shift_x=0.0):
    cd.lens = lens
    a, e = math.radians(az), math.radians(el)
    tgt = Vector((CEN.x, CEN.y, HGT * look_z))
    d = HGT * dist_k
    cam.location = tgt + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cd.shift_x = shift_x
    cd.dof.focus_distance = d


empties = [o for o in sc.objects if o.name.startswith('chain_target_')]


def use_action(key):
    act = next((a for a in bpy.data.actions if key in a.name.lower() and not a.name.startswith('chain_')), None)
    if act is None:
        raise SystemExit(f'no action {key}: {[a.name for a in bpy.data.actions]}')
    arm.animation_data.action = act
    for e in empties:
        e.animation_data.action = bpy.data.actions.get('chain_' + act.name + '_' + e.name[len('chain_target_'):])
    return int(act.frame_range[0]), int(act.frame_range[1])


def xray_setup():
    wm = body.modifiers.new('WIRE', 'WIREFRAME')
    wm.thickness = HGT * 0.0009
    wm.use_replace = True
    wmat = bpy.data.materials.new('WIRE')
    wmat.use_nodes = True
    n = wmat.node_tree.nodes
    n.remove(n['Principled BSDF'])
    em = n.new('ShaderNodeEmission')
    em.inputs[0].default_value = (0.55, 0.75, 1.0, 1)
    em.inputs[1].default_value = 1.6
    wmat.node_tree.links.new(em.outputs[0], n['Material Output'].inputs[0])
    body.data.materials.append(wmat)
    wm.material_offset = len(body.data.materials) - 1
    # bones as glowing sticks that follow the pose
    bmat = bpy.data.materials.new('BONE')
    bmat.use_nodes = True
    n = bmat.node_tree.nodes
    n.remove(n['Principled BSDF'])
    em = n.new('ShaderNodeEmission')
    em.inputs[0].default_value = (1.0, 0.22, 0.12, 1)
    em.inputs[1].default_value = 6.0
    bmat.node_tree.links.new(em.outputs[0], n['Material Output'].inputs[0])
    for pb in arm.pose.bones:
        L = pb.bone.length
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=L * 0.12, radius2=0, depth=L)
        st = bpy.context.active_object
        st.data.materials.append(bmat)
        st.parent = arm
        st.parent_type = 'BONE'
        st.parent_bone = pb.name
        # parented to the bone tail; move back to the middle, along +Y of the bone
        st.matrix_parent_inverse.identity()
        st.location = (0, -L / 2, 0)
        st.rotation_euler = (math.radians(-90), 0, 0)


def render_range(f0, f1, camfn, tag):
    only = [int(x) for x in os.environ.get('FRAMES', '').split(',') if x]
    for f in range(f0, f1):
        if FR and not (FR[0] <= f < FR[1]):
            continue
        if only and f not in only:
            continue
        p = os.path.join(OUT, f'{tag}_{f:04d}.png')
        if os.path.exists(p):
            continue
        sc.frame_set(f)
        camfn(f)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)


IDLE = os.environ.get('IDLE', 'relax')
if SHOT in ('turn', 'xray', 'rawturn'):
    a0, a1 = use_action(IDLE) if SHOT != 'rawturn' else (0, 1)
    span = a1 - a0
    N = {'turn': 240, 'xray': 90, 'rawturn': 90}[SHOT]
    off = 240 if SHOT == 'xray' else 0
    if SHOT == 'rawturn':
        for o in sc.objects:
            if o.type == 'LIGHT' and o.name == 'TOP':
                o.data.energy *= 0.5
    if SHOT == 'xray':
        xray_setup()
        floor.hide_render = True
    # idle loops: map frame -> action frame
    def cf(f):
        az = -25 + 360.0 * (f + off) / 270.0
        place(az, 7, 2.95, look_z=0.47)
        sc.frame_set(a0 + min(f, span))
    for f in range(N):
        if FR and not (FR[0] <= f < FR[1]):
            continue
        p = os.path.join(OUT, f'{SHOT}_{f:04d}.png')
        if os.path.exists(p):
            continue
        cf(f)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
elif SHOT in ('swing', 'swing2'):
    a0, a1 = use_action('swing')
    n = a1 - a0 + 40
    if SHOT == 'swing':
        render_range(a0, a0 + n, lambda f: place(-40 + 25 * (f - a0) / n, 5, 3.1, look_z=0.50, lens=50), 'swing')
    else:
        render_range(a0, a0 + n, lambda f: place(40 - 18 * (f - a0) / n, -4, 2.4, look_z=0.58, lens=50), 'swing2')
elif SHOT == 'hero':
    a0, a1 = use_action(IDLE)
    span = a1 - a0
    HN = int(os.environ.get('HERO_N', '150'))
    for f in range(HN):
        if FR and not (FR[0] <= f < FR[1]):
            continue
        p = os.path.join(OUT, f'hero_{f:04d}.png')
        if os.path.exists(p):
            continue
        k = f / (HN - 1.0)
        sc.frame_set(a0 + min(f, span))
        place(-12 + 14 * k, -6 + 4 * k, 3.0 - 1.1 * k, look_z=0.55 + 0.20 * k, lens=45 + 10 * k)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
print('DONE', SHOT)
