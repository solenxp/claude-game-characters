# raw tripo mesh as it comes out: clay material, no rig. blender -b -P raw_prep.py -- <raw.glb> <raw.blend>
import bpy, sys
argv = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
sc = bpy.context.scene
body = next(o for o in sc.objects if o.type == 'MESH')
m = bpy.data.materials.new('CLAY'); m.use_nodes = True
b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.42, 0.42, 0.44, 1); b.inputs['Roughness'].default_value = 0.55
body.data.materials.clear(); body.data.materials.append(m)
ad = bpy.data.armatures.new('RAWARM'); arm = bpy.data.objects.new('RAWARM', ad); sc.collection.objects.link(arm)
body.parent = arm; body.modifiers.new('ARM', 'ARMATURE').object = arm
bpy.ops.wm.save_as_mainfile(filepath=argv[1])
