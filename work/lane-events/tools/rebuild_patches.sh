#!/bin/sh
# Rebuild all diffs from the CURRENT live text (read-only) and verify them in isolated copies under build/. Never touches the live tree.
set -e
cd "$(dirname "$0")/.."
PY=/c/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe
rm -rf build/compose build/compose3
mkdir -p build/compose/src/Reimagined.OriginalFront build/compose/work/original-client-run
cp ../../src/Reimagined.OriginalFront/Program.cs build/compose/src/Reimagined.OriginalFront/
cp ../original-client-run/bridge_front.py ../original-client-run/zone_c.py build/compose/work/original-client-run/
# the items lane's own patches (not applied to live): zone_c.py.patch of that lane no longer applies, so only Program.cs and bridge_front.py
(cd build/compose && git apply ../../../lane-items/Program.cs.patch && git apply ../../../lane-items/bridge_front.py.patch)
$PY -B -X utf8 tools/make_patches.py
$PY -B -X utf8 tools/make_patches.py --base build/compose
# verify: after-items patches on the compose copy, standalone patches on a live copy
(cd build/compose && git apply --check ../../patches/after-items/Program.cs.patch ../../patches/after-items/bridge_front.py.patch && echo "after-items patches apply")
mkdir -p build/compose3/src/Reimagined.OriginalFront build/compose3/work/original-client-run
cp ../../src/Reimagined.OriginalFront/Program.cs build/compose3/src/Reimagined.OriginalFront/
cp ../original-client-run/bridge_front.py ../original-client-run/zone_c.py build/compose3/work/original-client-run/
(cd build/compose3 && git apply --check ../../patches/Program.cs.patch ../../patches/bridge_front.py.patch ../../patches/zone_c.py.patch && echo "standalone patches apply")
