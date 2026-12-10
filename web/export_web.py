# Bake a built character (.blend from build.py) into a web .glb with three clips: idle, walk, attack.
# The physics (scarf / chains / cloak) lives in empties + DAMPED_TRACK constraints in the .blend;
# here every bone's visual pose is sampled per frame, constraints are dropped and the result is keyed as plain bone motion.
# Written by Claude (Opus 5.5).
# blender -b <char.blend> -P export_web.py -- <out.glb> <idle_action> <attack_action> [tex_size]
import bpy, sys, time, json
from mathutils import Quaternion

sys.stdout.reconfigure(line_buffering=True)
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, IDLE, ATTACK = argv[0], argv[1], argv[2]
TEX = int(argv[3]) if len(argv) > 3 else 1024
T0 = time.time()
sc = bpy.context.scene
sc.render.fps = 30
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
body = next(o for o in sc.objects if o.type == 'MESH' and o.find_armature() == arm)
empties = [o for o in sc.objects if o.type == 'EMPTY' and '_target_' in o.name]
print('ARM', arm.name, 'BODY', body.name, 'EMPTIES', len(empties), 'ACTIONS', len(bpy.data.actions))


def assign(obj, act):
    ad = obj.animation_data or obj.animation_data_create()
    ad.action = act
    if hasattr(ad, 'action_slot') and act is not None and ad.action_slot is None and len(act.slots):
        ad.action_slot = act.slots[0]


def set_clip(name):
    assign(arm, bpy.data.actions[name])
    for e in empties:
        pre, suf = e.name.split('_target_')
        assign(e, bpy.data.actions[f'{pre}_{name}_{suf}'])


CLIPS = []
a = bpy.data.actions[IDLE]
CLIPS.append(('idle', IDLE, int(a.frame_range[0]), int(a.frame_range[1])))
CLIPS.append(('walk', 'walk', 97, 129))            # last of four cycles: the cloth has settled
a = bpy.data.actions[ATTACK]
CLIPS.append(('attack', ATTACK, int(a.frame_range[0]), int(a.frame_range[1]) + 20))  # +20: let the cloth settle after the hit

bones = [pb for pb in arm.pose.bones]
samples = {}
for out_name, src, f0, f1 in CLIPS:
    set_clip(src)
    rows = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        row = {}
        for pb in bones:
            m = arm.convert_space(pose_bone=pb, matrix=pb.matrix, from_space='POSE', to_space='LOCAL')
            loc, rot, _ = m.decompose()
            row[pb.name] = (loc.copy(), rot.copy())
        rows.append(row)
    samples[out_name] = rows
    print('SAMPLED', out_name, src, f0, f1, len(rows), round(time.time() - T0, 1))

# drop the physics rig: constraints, empties and every old action
for pb in bones:
    for c in list(pb.constraints):
        pb.constraints.remove(c)
for e in empties:
    bpy.data.objects.remove(e)
for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)

for out_name, rows in samples.items():
    act = bpy.data.actions.new(out_name)
    act.use_fake_user = True
    assign(arm, act)
    prev = {}
    for i, row in enumerate(rows):
        f = i + 1
        for pb in bones:
            loc, q = row[pb.name]
            if pb.name in prev and prev[pb.name].dot(q) < 0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
            prev[pb.name] = q
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = q
            pb.location = loc
            pb.keyframe_insert('rotation_quaternion', frame=f, group=pb.name)
            pb.keyframe_insert('location', frame=f, group=pb.name)
    act.frame_range = (1, len(rows))
    print('KEYED', out_name, len(rows), round(time.time() - T0, 1))
assign(arm, bpy.data.actions['idle'])

# textures down to web size
for img in bpy.data.images:
    if img.size[0] > TEX:
        img.scale(TEX, TEX)

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
                          export_anim_slide_to_zero=True, export_force_sampling=True, export_image_format='JPEG',
                          export_jpeg_quality=82, export_draco_mesh_compression_enable=True,
                          export_draco_mesh_compression_level=6, export_yup=True, export_lights=False, export_cameras=False)
import os
print('EXPORTED', OUT, round(os.path.getsize(OUT) / 1e6, 2), 'MB', round(time.time() - T0, 1), 's')
json.dump({'clips': {k: len(v) for k, v in samples.items()}, 'bones': len(bones), 'export_s': round(time.time() - T0, 1)},
          open(OUT.replace('.glb', '.json'), 'w'))
