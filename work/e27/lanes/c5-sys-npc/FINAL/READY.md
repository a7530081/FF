# READY: c5-sys-npc (2026-12-12)

**Verdict: ready-data-only** (inert Python service with no caller + evidence JSON; no hook; nothing reachable in the client).

**Version chosen:** ours (`e27_npc_service.py`, from Codex's two-step preview/confirm idea; Codex `solo-round3/npc/npc.py` not adopted: it accepted any/no allowed-lambda, took a free name lambda, left stuck pending requests). No `work/codex/takeover2/c5-sys-npc` exists, so no alternative to merge. Scope note: the Codex row is barber/rename/custom-NPC-dialog, not NPC residency (that stays with other lanes).

## Review done here (no REVIEW.md existed)
- `git apply --check` repo root at HEAD f61df076: OK. Real apply in an empty scratch git repo: OK. New files only (3), LF.
- Inert/default-off: `Service(enabled=False)`; no caller anywhere; no import, no socket/subprocess/network. No private path in patch or STATUS (grep 0).
- Names/values vs the TC sheets (read with `tools/job_audit/local_excel.read_sheet` on named_tables): Addon 2888/2980/3480 = 更改名稱; Addon 8451 = 客房內追加了「美容師傳喚鈴」。可以直接召喚出美容師了！; Lobby 83 text equals the evidence text; Lobby 1224 exists and mentions 改名/重新編輯角色; Error 13004 = 無法使用指定的角色名。請嘗試使用其他名字。 (matches the NACK 0x0BDB/13004 comment in chara_lobby.py); HairMakeType 32 rows x 1112 columns. 8 of 8 checked entries match, nothing invented (fee and allowed-set stay OPEN and are refused when unknown).
- Tests assert something: `e27_npc_check.py` covers switch off, unknown fee, disallowed value, no-op, missing allowed-test, one pending per actor, wrong token, replay, used token, insufficient gil, taken (case-insensitive) and over-long names. No multi-human features.
- Check run in scratch with `chara_lobby.py` copied in: `e27_npc_check: PASS`.
- No .NET compiled (no C# in the lane), no server, no game.

## Files in FINAL
`c5-sys-npc.patch` (unchanged content), `HOOKS.md` (none required), `STATUS.md`, `READY.md`.

## Files the patch adds (3)
- `data/original-client/e27-sys-npc/evidence.json`
- `work/original-client-run/e27_npc_check.py` (imports `chara_lobby`, existing in HEAD)
- `work/original-client-run/e27_npc_service.py`

## Hooks / switch
No hook. `Service(enabled=<env switch>)` is only constructed by a future lobby/event front once the barber/rename packet is measured. No env switch name is defined yet (default object flag off). Optional: add `e27_npc_check.py` to the offline test list.

## What it would make playable
Playable-after-integration count: **0**. Barber (美容師傳喚鈴 in the inn room), rename and CustomTalk dialogs each need: the inn-room bell event (docs/original-client-play.md gap 3), a barber fee and hair allowed-set (no local source), the rename entry/packet (lobby actions 3/5/6/7/14/15/21 currently Nack), client reaction. Shortest measurement is in STATUS.

## Conflicts with other lanes
None found: no other lane defines barber/rename (grep of lane patches/registers/HOOKS/STATUS for `e27_npc`, `HairMakeType`: only WAVE5-SUMMARY mentions this lane). Relies on the existing `chara_lobby.name_problem` / `name_taken` rule (not duplicated).
