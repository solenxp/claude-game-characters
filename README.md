# One sentence to a game character: Claude + Tripo + Blender

Type one sentence. Claude Code turns it into a Tripo mesh, cleans it, rigs it, finds the scarf or chain by its colour, hangs it on spring physics, keys an idle and an attack, and renders a turntable. You don't draw or rig anything yourself, and Blender runs in the background the whole time.

Every script here is the one that made the characters in `examples/`, with the real numbers from those runs.

| character | Tripo mesh | game mesh | bones | what moves |
|---|---|---|---|---|
| [ashen ronin](examples/ashen-ronin/prompt.md) | 1,932,936 triangles | 59,999 | 27 | crimson scarf, 2 tails on springs |
| [plague alchemist](examples/plague-alchemist/prompt.md) | 1,926,892 triangles | 60,000 | 32 | brass chain on the floor + lantern on a chain |

## You need

- Claude Code
- Tripo Studio account with the Tripo Studio MCP connected to Claude Code
- Blender 4.2 or newer (we run 5.3)
- ffmpeg and Python with Pillow (only for the final video cut)

## Run it

```
git clone https://github.com/solenxp/claude-game-characters
cd claude-game-characters
claude
```

Then tell Claude what you want:

```
make me a game character: a frost witch with a long blue cloak and a staff with a hanging crystal
```

`CLAUDE.md` tells Claude the pipeline and the mistakes we already hit. It copies the closest example and adapts it.

To rerun an example on your own Tripo model, put the glb at `examples/<name>/tripo/raw.glb` and run:

```
BLENDER=/path/to/blender bash examples/plague-alchemist/run.sh
```

## What each script does

| file | job |
|---|---|
| `raw_prep.py` | raw Tripo mesh in clay for the before / after shot |
| `build.py` | weld, decimate to 60k before skinning, rig, find the moving parts by colour, bone chains, bake verlet physics |
| `autorig.py` | skeleton from the mesh proportions, skin weights, idle and attack keys |
| `render.py` | EEVEE 1280x720 shots: turntable, x-ray with bones, attack, hero |
| `make.py` | ~25 s 16:9 cut with music |

## What broke in our runs

- Tripo auto-rig sat in the queue for 30 minutes and never started. Claude's own rig took under a minute.
- Asked for an A-pose, got a T-pose. Both runs.
- The character faced the wrong way, so the arms bent backwards. Render one still from each side before you key anything.
- The forearm went through the belly in the attack pose. Check elbows in the frames.
- Coat tatters near the hand got picked up as chain. The colour filter (brass or glass, at least 35% of the piece) fixed it.

MIT license.
