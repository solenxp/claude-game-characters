# ember knight

## Tripo prompt (text to 3D, HD model, 4K PBR)

```
Full-body game character in A-pose, an ember knight, a furnace stoker in armour: soot-black battered steel plate armour with glowing orange ember cracks at the joints, a closed bucket great helm with a narrow eye slit glowing orange, a heavy chain-mail skirt, black leather gauntlets, heavy steel boots. A long deep royal-blue wool cloak hangs from both shoulders down to the calves behind him, ragged at the hem. His right hand holds a huge two-handed greatsword pointing straight down beside his right leg, the tip just above the floor; the blade is forge-hot, glowing bright orange and yellow with molten cracks. Stylized realistic, souls-like, clean silhouette, arms held away from the body, the sword does not touch the leg or the cloak.
```

## What Claude Code was asked

```
You have the Tripo MCP and Blender on this PC. Build me a game character for a 16:9 showcase clip. Run Blender in the background only (blender -b -P), never open the window.
1. Tripo: text to 3D, HD model, 4K PBR textures, the prompt above.
2. One bpy script: merge the split vertices, decimate to 60k triangles before skinning, find the head, the shoulders, the fist and the blade from the mesh itself, build a skeleton and skin it. The sword gets its own bone in the hand.
3. Find the cloak by the blue in the base colour texture, grow it into the lining, keep it away from the arms and legs, and give it 6 bone chains of 6 bones.
4. Bake verlet physics into the cloak, driven by the animated body: gravity, wind, the floor, and the torso and leg capsules it can't pass through.
5. Key an idle and a greatsword strike: wind up, hit down, follow through. Dark studio, orange fire rim and blue rim, the blade glows, two flickering point lights and embers ride on the sword bone.
6. Render 1280x720 in eevee, then cut about 22 seconds in ffmpeg with the raw tripo mesh next to the finished knight in the first frame.
Log the real numbers at every step: triangles, bones, seconds.
```

## Real numbers from this run

| step | result |
|---|---|
| Tripo text to 3D | 1,970,892 triangles, 2 min 20 s, ~75 credits |
| weld + decimate | 44,244 duplicate vertices merged, 59,999 triangles |
| colour classes | 5,685 blue (cloak), 1,779 hot (blade) vertices |
| rig (`knight_rig.py`) | 20 bones: 19 body + 1 sword, landmarks found from the asymmetric pose |
| sword | 1,965 vertices rigid on the sword bone, guard found at 0.625 of the height |
| cloak | grown into 1,738 lining vertices, 6 chains × 6 bones = 36 bones, verlet with wind, floor, torso and leg capsules |
| total | 56 bones, `build.py` 50.5 s |

Tripo ignored the pose: one arm straight out, the sword in the left hand instead of the right, blade pointing at the floor. `knight_rig.py` builds the skeleton from what's there instead of assuming an A-pose.

## Three things we tested on this knight

- **Tripo's own rig + text-to-motion + retarget.** Rig 2 min 08 s, 78 bones with fingers and twist bones. "Greatsword Diagonal Slash" from text in 7 s, retarget 5 s. The slash works but ends flat, the sword never reaches the floor, and the cloak is skinned to the body like armour with no physics. Good as a start; the strike and the cloak here are keyed and simulated by our script.
- **[blender-skills](https://github.com/EL4CTEO/blender-skills) as checks for Claude Code.** `rig_check` (2 s) found 1,954 cloak vertices whose weights didn't sum to 1, a real bug, fixed by the normalisation pass in `build.py`. `qa_check` (10 s) listed z-fighting, back-to-back faces and zero-area UVs, all from the Tripo mesh.
- **[Wiggle 2](https://github.com/shteeve3d/blender-wiggle-2) on the cloak instead of our verlet.** In Blender 5.3 run in the background its callbacks crash, and with a collider it fails outright. Without colliders the cloak swings harder but goes through the legs. We kept our verlet.
