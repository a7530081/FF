#!/bin/sh
# scratch build + run helper (lane tool, not part of the patch): sh sync_build.sh [test args]
R=/d/Download/remake; S="C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/pld"
cp -r $R/work/e27/lanes/kit-PLD/stage-src/src $R/work/e27/lanes/kit-PLD/stage-src/tests $R/work/e27/lanes/kit-PLD/stage-src/tools "$S/work/"
rm -rf "$S/stage" "$S/work/data/jobs/e28-kits"
$R/work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 $R/work/e27/lanes/kit-PLD/build_kit_pld.py "$S/work" "$S/stage" >/dev/null || exit 1
cp -r "$S/stage/data" "$S/work/"
export DOTNET_CLI_HOME="$R/work/engine_route/dotnet-home" NUGET_PACKAGES="$R/work/engine_route/nuget" MSBuildEnableWorkloadResolver=false DOTNET_NOLOGO=1
cd "$S/work" && "$R/work/engine_route/dotnet/dotnet" build tests/Reimagined.KitPld.Checks -c Release --artifacts-path "$S/art" -m:1 2>&1 | grep -E "error|警告|錯誤" | head -20
"$R/work/engine_route/dotnet/dotnet" "$S/art/bin/Reimagined.KitPld.Checks/release/Reimagined.KitPld.Checks.dll" "$S/work" "$@"
