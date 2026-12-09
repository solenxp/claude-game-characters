#!/usr/bin/env bash
# Full pipeline for this example, Blender in the background only.
# Needs: tripo/raw.glb (the Tripo text-to-3D model, see prompt.md), Blender 4.2+ (tested on 5.3), ffmpeg, python + pillow.
#   BLENDER=/path/to/blender bash run.sh
set -e
cd "$(dirname "$0")/src"
B=${BLENDER:-blender}
export FACE=${FACE:--90} SAMPLES=16 FIRE_W=18 EMIT=1.5 VIEW=Standard
mkdir -p ../render
# 1. the raw Tripo mesh in clay, for the before / after shot
$B -b --factory-startup -P raw_prep.py -- ../tripo/raw.glb ../tripo/raw.blend
$B -b ../tripo/raw.blend -P render.py -- ../render/raw rawturn
# 2. weld, decimate, rig from the asymmetric pose, sword bone, cloak chains, bake  (writes stats.json)
$B -b --factory-startup -P build.py -- ../tripo/raw.glb knight.blend stats.json
# 3. shots
for shot in turn swing hero; do
  HERO_N=180 $B -b knight.blend -P render.py -- ../render/final $shot
done
AZ_OFF=110 $B -b knight.blend -P render.py -- ../render/final swing2
# 4. ~22 s 16:9 cut with music from src/music/ (MUS=<file> M0=<start second>)
python make.py
