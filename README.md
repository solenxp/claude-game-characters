# One sentence to a game character: Claude + Tripo + Blender

Type one sentence. Claude Code turns it into a Tripo mesh, cleans it, rigs it, finds the scarf or chain by its colour, hangs it on spring physics, keys an idle and an attack, and renders a turntable. You don't draw or rig anything yourself, and Blender runs in the background the whole time.

Every script here is the one that made the characters in `examples/`, with the real numbers from those runs.

| character | Tripo mesh | game mesh | bones | what moves |
|---|---|---|---|---|
| [ashen ronin](examples/ashen-ronin/prompt.md) | 1,932,936 triangles | 59,999 | 27 | crimson scarf, 2 tails on springs |
| [plague alchemist](examples/plague-alchemist/prompt.md) | 1,926,892 triangles | 60,000 | 32 | brass chain on the floor + lantern on a chain |
| [ember knight](examples/ember-knight/prompt.md) | 1,970,892 triangles | 59,999 | 56 | blue cloak, 6 chains on verlet with wind + a glowing greatsword on its own bone |

## Play them

**https://solenxp.github.io/claude-game-characters/**

All three in a small three.js arena: WASD to walk, Space or click to attack, 1 / 2 / 3 to switch, drag to turn the camera. On a phone: stick on the left, HIT on the right. Each character is one `.glb` of 1 to 1.4 MB with three clips: idle, walk, attack. The scarf, the chains and the cloak still move, because their physics is baked into the bones.

How the game files were made (`web/`):

| file | job |
|---|---|
| `patch_walk.py` | adds a walk clip (4 cycles of 32 frames) to each example's keys, so the cloth sim runs on the walk too |
| `export_web.py` | samples every bone's final pose per frame (physics included), drops the empties and constraints, keys plain bone motion, textures to 1024, Draco, one .glb |

```
blender -b knight.blend -P web/export_web.py -- knight.glb relax swing   # the .blend that build.py saved
```

The game itself is `docs/` (plain three.js from a CDN, no build step).

## Poke the Boss

**https://solenxp.github.io/claude-game-characters/boss/**

Three newer bosses on one page, in `docs/boss/`. Poke the sumo toad and his belly ripples. The oni follows your cursor with four katanas and cuts where you click. Type a 2027 promise for the puppet king and his nose grows off the screen. The page opens with the link to [the post on X](https://x.com/Solenxp). Plain three.js, no build step.

## You need

- Claude Code
- Tripo Studio account with the Tripo Studio MCP connected to Claude Code
- Blender 4.2 or newer (we run 5.3)
- ffmpeg and Python with Pillow (only for the final video cut)

- Add `walk` to your keys first (see `web/patch_walk.py`), or the walk clip will be missing.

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
| `autorig.py` / `knight_rig.py` | skeleton from the mesh proportions, skin weights, idle and attack keys (`knight_rig.py` handles a one-arm-out pose with a sword) |
| `render.py` | EEVEE 1280x720 shots: turntable, x-ray with bones, attack, hero |
| `make.py` | ~25 s 16:9 cut with music |

## What broke in our runs

- Tripo auto-rig sat in the queue for 30 minutes and never started. Claude's own rig took under a minute.
- Asked for an A-pose, got a T-pose. Both runs.
- The character faced the wrong way, so the arms bent backwards. Render one still from each side before you key anything.
- The forearm went through the belly in the attack pose. Check elbows in the frames.
- Coat tatters near the hand got picked up as chain. The colour filter (brass or glass, at least 35% of the piece) fixed it.
- Tripo put the knight's sword in the wrong hand and one arm straight out. `knight_rig.py` finds the head, fist and blade from the mesh instead of assuming a pose.
- The cloak and the back of the thighs came out of Tripo as one layer, so a hard swing still stretches it a little. You only see it from behind.
- 1,954 cloak vertices had weights that didn't add up to 1. [blender-skills](https://github.com/EL4CTEO/blender-skills) `rig_check` caught it in 2 seconds.

## What we tested and didn't keep

On the knight we tried Tripo's own rig with text-to-motion and Wiggle 2 on the cloak. Results and why we kept our own scripts are in [examples/ember-knight/prompt.md](examples/ember-knight/prompt.md).

MIT license.
