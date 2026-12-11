#!/bin/bash
# Sync work/lane-items/changed/ into the isolated build copy work/lane-items/build/ and build + run the item checks there.
# Never touches the live src/ or tests/ trees. Needs the project's own SDK (work/engine_route/dotnet), used read-only.
set -e
LANE="$(cd "$(dirname "$0")" && pwd)"
case "$LANE" in */work/lane-items) ;; *) echo "not inside work/lane-items: $LANE"; exit 2;; esac
B="$LANE/build"
mkdir -p "$B/src/Reimagined.Runs" "$B/tests/Reimagined.Items.Checks" "$B/tmp"
cp "$LANE"/changed/src/Reimagined.Runs/*.cs "$B/src/Reimagined.Runs/"
cp "$LANE"/changed/tests/Reimagined.Items.Checks/* "$B/tests/Reimagined.Items.Checks/"
if [ -f "$LANE/changed/src/Reimagined.OriginalFront/InventoryHost.cs" ]; then
  cp "$LANE/changed/src/Reimagined.OriginalFront/InventoryHost.cs" "$B/src/Reimagined.OriginalFront/"
fi
export DOTNET_CLI_HOME="$B/dotnet-home" DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1
DN="$LANE/../engine_route/dotnet/dotnet.exe"
cd "$B/tests/Reimagined.Items.Checks"
"$DN" build -nologo -v q 2>&1 | grep -E "error|warn|成功|失敗" | sort -u || true
"$DN" run --no-build -nologo
