# READY: enc-arr-d3

Verdict: ready-data-only. Five inert encounter-script files (CFC 9, 11, 12, 13, 58) plus checker; nothing was seen in the client.

Switch: none; every file has `registered:false`, `enabled:false`, `winCondition` OPEN. Nothing reads them until an integrator wires HOOKS.md item 1.

Apply: `git apply work/e27/lanes/enc-arr-d3/enc-arr-d3.patch` (new files only), then `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e28/enc_arr_d3/check_enc_arr_d3.py --selftest`.

Unblocks: per-boss ability lists with MEASURED TC names/casts/ranges, 改編 cooldown fallback scripts, fallback HP, trash packs and loot rows for these five duties; Garuda phase order (web-sourced).
Conflicts: none with duty-1..3 / blk-duty-bosses (they bind boss-down, this lane binds abilities; both keyed by BNpcName). CFC 13 has no usable action rows (7.4 rework not in TC 7.3): auto-attack only. Out of range/not authored: 沙斯塔夏溶洞, 黃金谷; 「奧拉姆地下靈殿」 has no TC row.
