# Game character from one sentence: Tripo + Blender, driven by Claude Code

You are building a rigged, animated game character from a single sentence the user gives you. The two finished runs in `examples/` are your reference: copy the closest one into `examples/<new-name>/` and adapt it. Don't start from a blank file.

## Pipeline

1. **Sentence → Tripo prompt.** Write a full-body prompt in the style of `examples/*/prompt.md`:
   - "Full-body game character in A-pose", "arms held away from the body", "clean silhouette".
   - Hands empty or holding one clear object. Anything that should move (scarf, cape, chain, hair) gets its own distinct colour, because step 4 finds it by colour.
   - Say where moving parts hang and that they don't touch the body.
2. **Tripo text to 3D** through the Tripo Studio MCP: HD model, PBR, detailed 4K textures. Save the glb as `examples/<name>/tripo/raw.glb`. Note the time and the credits.
3. **`build.py`** (Blender in the background only: `blender -b --factory-startup -P build.py -- raw.glb out.blend stats.json`):
   - merge split vertices (`remove_doubles 1e-5`), decimate to ~60k triangles **before** skinning;
   - `autorig.py`: skeleton from mesh proportions (arm line = the widest unbroken horizontal strip, legs = two clusters at knee height), inverse-distance weights, top 3 bones per vertex, left and right never mixed;
   - check which way the character faces before keying anything (render one still from each side, see `FACE` in `render.py`).
4. **What moves.** Find it by colour in the base colour texture (`build.py` of both examples shows how), split into connected pieces, give each piece a bone chain, bake verlet springs driven by the animated parent bone. Add collision: floor, an ellipse around the body or coat.
5. **Clips.** Key an idle and one action with bone directions (`solve_pose` / `key_pose` in `autorig.py`). Check elbows and hands in the frames: a forearm through the belly is the most common bug.
6. **Render** with `render.py` (EEVEE 1280x720, turntable, action shots, raw clay mesh for the before / after), then `make.py` for a ~25 s 16:9 cut.
7. Write every real number into `stats.json` and `prompt.md`: triangles before / after, bones, seconds, credits.

## Rules

- Never open the Blender window. Background runs only, one script per step, logs to files.
- Real numbers only. If a step failed and you redid it, say so in `prompt.md`.
- Tripo auto-rig can sit in the queue for a long time. Our own `autorig.py` is the default.
- Tripo often returns a T-pose even when asked for an A-pose, and sometimes an asymmetric pose (one arm out, a weapon in the other hand). `autorig.py` handles A and T; for asymmetric poses start from `examples/ember-knight/src/knight_rig.py`.
- A weapon goes on its own rigid bone in the hand (see the ember knight). Normalise weights to 1 at the end of `build.py`.
