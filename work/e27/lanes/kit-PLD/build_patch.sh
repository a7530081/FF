#!/bin/sh
# lane tool: assemble the patch stage tree and build kit-PLD.patch (NEW files only). sh build_patch.sh
R=/d/Download/remake; L=$R/work/e27/lanes/kit-PLD; S="C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/pld"
rm -rf "$S/pstage"; mkdir -p "$S/pstage"
cp -r $L/stage-src/src $L/stage-src/tests $L/stage-src/tools "$S/pstage/"
rm -rf "$S/pstage/tests/Reimagined.KitPld.Checks/bin" "$S/pstage/tests/Reimagined.KitPld.Checks/obj"
cp $L/build_kit_pld.py "$S/pstage/tools/e28_kits/build_kit_pld.py"
$R/work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 $L/build_kit_pld.py "$S/work" "$S/pstage" >/dev/null || exit 1
mkdir -p $L/FINAL
$R/work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 $L/make_patch.py "$S/pstage" $L/FINAL/kit-PLD.patch
