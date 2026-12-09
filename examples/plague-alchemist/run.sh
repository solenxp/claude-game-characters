#!/usr/bin/env bash
# Full pipeline for this example, Blender in the background only.
# Needs: tripo/raw.glb (the Tripo text-to-3D model, see prompt.md), Blender 4.2+ (tested on 5.3), ffmpeg, python + pillow.
#   BLENDER=/path/to/blender bash run.sh
set -e
cd "$(dirname "$0")/src"
B=${BLENDER:-blender}
mkdir -p ../render
# 1. the raw Tripo mesh in clay, for the before / after shot
$B -b --factory-startup -P raw_prep.py -- ../tripo/raw.glb ../tripo/raw.blend
FACE=${FACE:--90} $B -b ../tripo/raw.blend -P render.py -- ../render/raw rawturn
# 2. weld, decimate, rig, cloth / chains, bake  (writes stats.json with the real numbers)
$B -b --factory-startup -P build.py -- ../tripo/raw.glb alchemist.blend stats.json
# 3. shots
for shot in turn swing swing2 hero; do
  FACE=${FACE:--90} $B -b alchemist.blend -P render.py -- ../render/final $shot
done
# 4. ~25 s 16:9 cut with music from src/music/ (MUS=<file> M0=<start second>)
python make.py
