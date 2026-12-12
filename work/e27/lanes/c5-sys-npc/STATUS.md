# c5-sys-npc STATUS
Codex proposal: work/codex/systems/task25-coverage.md row "理髮、改名與自訂 NPC 對話" -> solo-round3/npc (README, npc.py, checks.py, npc.patch, sample.json). Note: the row is barber/rename/custom-NPC-dialog, not NPC behaviour/residency; NPC residency is owned by other lanes (docs/territory-npcs.md) and is not touched. No other e27 lane covers barber/rename (grep of lane folders: none). Chosen version: ours (e27_npc_service.py), derived from Codex's two-step idea; Codex's file is not adopted as-is.

## Decisions
1. Two-step preview/confirm transaction (hair, rename): 要改 -> adopted as e27_npc_service.py, default-off, no caller. Changes vs Codex: fee must be an int from a verified source (none exists locally, OPEN) and allowed-test is mandatory (Codex accepted any lambda, including none); rename uses the project's single name rule chara_lobby.name_problem + name_taken (Codex took a free lambda, which would be a second rule set); abort() for disconnects (Codex leaves a stuck pending); no-op changes refused; failed confirm keeps request pending.
2. Barber hair change (美容師傳喚鈴, inn room): 先留. Needs the inn room/bell event (docs/original-client-play.md gap 3, not built), fee and the hair allowed-set; none exist locally or on wire.
3. Rename entry: 先留. Three Addon rows say 更改名稱 but none gives eligibility; lobby actions 3/5/6/7/14/15/21 currently Nack 2002/13006 (docs/original-client-charamake.md row 12), client reaction unverified.
4. 自訂 NPC 對話 (CustomTalk, 959 rows): 先留. Not in Codex's code (only the title); would belong to the quest/event lanes.
5. Codex checks.py cases (off, cancel, confirm, replay): all reproduced in e27_npc_check.py plus negatives (unknown fee, disallowed value, no-op, one pending per actor, wrong token, insufficient gil, used token, taken/over-long name).

## Evidence
- MEASURED (TC sheets via tools/job_audit/local_excel.read_sheet): Addon 2888/2980/3480 = 更改名稱; Addon 8451 = 客房內追加了「美容師傳喚鈴」。可以直接召喚出美容師了！; HairMakeType 32 rows x 1112 unnamed columns; Lobby 83 and 1224 mention editing appearance / renaming through "取得角色情報". Stored in data/original-client/e27-sys-npc/evidence.json.
- MEASURED (code): chara_lobby.name_problem / name_taken / NACK_NAME_TAKEN = (0x0BDB, 13004).
- INFERRED: HairMakeType columns are CharaMakeCustomize row ids (no schema applied); name bounds are the lobby's own INFERRED rule.
- OPEN: barber fee; hair allowed-set; rename eligibility and packet; barber/bell event packets; any client behaviour.

## Switches
e27_npc_service.Service(enabled=False) default; module has no caller. No host (.NET) file written: no persistence or packet hook exists to attach to, so none was compiled or run.

## Ran
- python -I -B -X utf8 e27_npc_check.py in a scratch tree with chara_lobby.py copied: PASS.
- git apply --check from repo root: OK. No game, server, .NET or client.

## Shortest live measurement
Owner opens the inn room bell (after gap 3 is built) or the lobby character menu "取得角色情報" with a packet capture on loopback: log the first opcode/payload after choosing the barber or rename entry, and the displayed price. Settles packet layout, fee and eligibility.

## Owner decisions (conservative defaults)
Barber/rename stay off; no price is invented (refuse when unknown); rename follows the existing lobby name rule.
