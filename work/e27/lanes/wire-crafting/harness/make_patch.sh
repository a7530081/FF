#!/bin/sh
# Builds ../wire-crafting.patch from ../stage (new files only, LF). Run from anywhere; writes only inside the lane folder.
cd "$(dirname "$0")/../stage" || exit 1
out=../wire-crafting.patch
: > $out
for f in src/Reimagined.OriginalFront/E27/CraftingWire.cs src/Reimagined.OriginalFront/E27/CraftingWireChecks.cs \
         work/original-client-run/e27_crafting_flow.py work/original-client-run/e27_crafting_replay.py; do
  git diff --no-index --no-color --binary /dev/null "$f" | sed "s#^+++ b/.*#+++ b/$f#; s#^diff --git a/.* b/.*#diff --git a/$f b/$f#" >> $out
done
echo "wrote $out"
