#!/bin/sh
# Regenerates the static dumps of this lane (read-only on work/original-client-run/game/ffxiv_dx11.exe; no launch, no network).
PY="D:/Download/remake/work/original-client-study/venv/Scripts/python.exe -B"
cd "$(dirname "$0")"
$PY d.py a0fee0 a10992 > raise_a0fee0.asm                 # Revive dialog callback: CT 200 {8|5}, CT 205, CT 0x89c
$PY d.py a10090:b98 > revive_module.asm                    # Revive update (status 148 -> dialog kind 2)
$PY d.py ae99f0:724 aea120:1f0 ae9022:5fc > agent_revive.asm
$PY d.py 862760 862570:20 8625a0:20 864be0 861320 80f2e0 80f2f0 > status_getters.asm
$PY d.py 8206a0:166 81dca0 > prepzone2.asm                 # PrepareZoning: hide branches, fade, flags, warp type
$PY d.py 81dae0:3920 > warpinfo_all.asm                    # WarpInfo methods incl. update (state 5 -> CT 201) and InitZone
$PY d.py 8209a0:300 > actorsetpos_8209a0.asm               # ActorSetPos: warp type 5/8 timeline reset, state 5
$PY d.py 8a5760:2e4 > am_cancel_8a5760.asm                 # ActionManager cancel (Condition 0x1e clear site A)
$PY d.py 8c3670:218 > castcancel_8c3670.asm                # Character::CancelCast (AC 15 target)
$PY d.py 8c4540:350 > castupdate_8c4540.asm                # per-frame cast update
$PY d.py 8c4890:1d8 > eventaction_end_8c4890.asm           # cast completion (Condition 0x1e clear site B)
$PY d.py 8c2940:570 > castfinish_8c2940.asm                # plays EventAction+0xa end timeline
$PY d.py 891c10:f0 > eventaction_start_891c10.asm
$PY d.py 8a54f0:1b0 8a5a50:40 > am_eventcast_8a54f0.asm
$PY d.py 17c2176:1c0 > ac_dispatch_cases.asm               # AC 921 / ACT 791 / ACS 522 -> 0xa73d80 argument mapping
$PY d.py 9a3bd0:146 > ef_castdone_9a3bd0.asm
$PY warptype_strs.py > warptype_strs.txt                   # WARP_TYPE_* Lua constants
C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -B sheets.py > sheets_out.txt
