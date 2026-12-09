# plague alchemist

## Tripo prompt (text to 3D, HD model, 4K PBR)

```
Full-body game character in A-pose, a plague alchemist: black wide-brimmed leather hat, bone-white bird-beak plague mask with round amber glass eyes, long charcoal-grey waxed coat down to the shins with a ragged hem, rust-brown leather belt with three small glass potion vials (red, blue, purple), dark brown leather gloves, tall black boots. His right hand holds a long bright brass chain that hangs straight down, and at the end of the chain, at knee height and clear of the legs, hangs a brass lantern with glowing green glass. Stylized realistic, souls-like, clean silhouette, arms held away from the body, the chain and the lantern do not touch the body or the coat.
```

## What Claude Code was asked

```
You have the Tripo MCP and Blender on this PC. Build me a game character for a 16:9 showcase clip. Run Blender in the background only (blender -b -P), never open the window.
1. Tripo: text to 3D, HD model, 4K PBR textures, the prompt above.
2. One bpy script: merge the split vertices, decimate to 60k triangles before skinning, build a skeleton from the mesh proportions and skin it. Find the arm line where the body is one unbroken strip, so the chains hanging from the hands can't fool it.
3. Find everything that hangs from the hands by its brass and green glass in the base colour texture, drop coat pieces that aren't brass, give each chain its own bone chain and the lantern one rigid bone at the end.
4. Bake verlet physics into the chains, driven by the animated hands: gravity, the floor, and an ellipse around the coat they can't pass through.
5. Key an idle with the lantern held up and a lantern swing with a step. Dark studio, green and blue rims, the glass glows and a green point light rides on the lantern bone.
6. Render 1280x720 in eevee, then cut about 22 seconds in ffmpeg with the raw tripo mesh next to the finished character in the first frame.
Log the real numbers at every step: triangles, bones, seconds.
```

## Real numbers from this run

| step | result |
|---|---|
| Tripo text to 3D | 1,926,892 triangles, 2 min 49 s with the queue, ~75 credits |
| weld | 36,414 duplicate vertices merged |
| decimate | 60,000 triangles |
| rig (`autorig.py`) | 19 body bones |
| what hangs from the hands | 3,873 vertices (lantern) + 2,202 (heavy chain), 101 coat vertices dropped by colour |
| chains | 6 + 7 bones, lantern rigid on the last one, verlet with gravity, floor and coat |
| total | 32 bones, `build.py` 69 s |

Tripo gave a T-pose instead of the A-pose and put a second chain in the other hand. The script handles both: two chains, two kinds of physics.
