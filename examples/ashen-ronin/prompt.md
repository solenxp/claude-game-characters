# ashen ronin

## Tripo prompt (text to 3D, HD model, 4K PBR)

```
Full-body game character in A-pose, a lone ronin swordsman: wide conical straw hat shading a cracked white oni half-mask, long tattered crimson scarf hanging down the back to the knees, dark lacquered layered samurai armor over indigo robes, katana in a black scabbard at the left hip, cloth-wrapped forearms, straw sandals. Stylized realistic, souls-like, clean silhouette, arms held away from the body.
```

## What Claude Code was asked

```
You have the Tripo MCP and Blender on this PC. Build me a game character for a 16:9 showcase clip. Run Blender in the background only (blender -b -P), never open the window.
1. Tripo: text to 3D, HD model, 4K PBR textures, the prompt above.
2. One bpy script: merge the split vertices, decimate to 60k triangles before skinning, build a skeleton from the mesh proportions and skin it, never let the left arm pull right side vertices.
3. Find the scarf in the base colour texture, give each hanging tail its own bone chain and bake spring physics into it, driven by the chest.
4. Key an idle and a sword-draw cut. Dark studio, warm key light, red and blue rims, a turntable.
5. Render 1280x720 in eevee, then cut about 25 seconds in ffmpeg with the raw tripo mesh next to the finished character in the first frame.
Log the real numbers at every step: triangles, bones, seconds.
```

## Real numbers from this run

| step | result |
|---|---|
| Tripo text to 3D | 1,932,936 triangles, 3 textures 4096², 1 min 57 s, 75 credits |
| weld | 34,854 duplicate vertices merged |
| decimate | 59,999 triangles |
| rig (`autorig.py`) | 19 body bones |
| scarf | found by its red in the texture, 2 tails (206 and 324 vertices), 4 bones each, verlet springs baked |
| total | 27 bones, whole `build.py` under a minute |

Tripo's own auto-rig sat in its queue for 30 minutes and never started, so the rig here is Claude's.
