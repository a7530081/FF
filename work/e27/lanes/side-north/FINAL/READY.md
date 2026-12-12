# side-north FINAL (2026-12-12, against HEAD 26eea7f6)

## Verdict
**ready-data-only**. The patch adds inert data plus its checker. Nothing runs until the integrator merges `register` into playable.json. Engineering data only; nothing here was observed in the client.

## Version chosen
Merge of the two versions. The 100 JSON files are byte-identical in both, checked with `diff -rq` after applying each patch in an empty scratch repo.
- 97 definition, scene and inventory JSON + register.json + sheet-snapshot.json: **Codex** `work/codex/takeover2/side-north/replacement.patch`. Reason: same bytes as ours, so either works. Codex's file set already drops the builder.
- `build_defs.py` + `pipeline/` (9 files): **Codex** (left out of the patch). Reason: these files held the machine-default paths (REVIEW fix 1). The repo does not need them at run time. A copy with every default removed is in `FINAL/tools/`: `--repo`, `--tc`, `--work` and `--out` are required, and `E27SN_REPO`/`E27SN_TC`/`E27SN_OUT` must be set, with no fallback. Rebuilt from FINAL/tools at HEAD, the 100 JSON came out byte-identical to the patch.
- `check_defs.py` + `test_check_defs.py`: **ours** (kept in the patch; Codex dropped them). Reason: they are the lane's only verification, and they have no absolute default (paths come from `__file__` or `--repo`). Codex itself lists them as "not run". They pass without the builder present (below).

## Files the patch adds (`FINAL/side-north.patch`, 102 new files, sha256 99b5b5c1...e417)
All files are under `data/original-client/quests/e27-side-north/`:
- `<questId>.json` x76
- `scenes/<questId>.json` x21
- `inventory.json`, `register.json`, `sheet-snapshot.json`
- `check_defs.py`, `test_check_defs.py`

`git apply --check FINAL/side-north.patch` from the repo root: OK. `FINAL/register.json` is a copy of the patched register.json.

## Hooks the integrator must add
1. Append **19 of the 21** `register.register` entries to `data/original-client/quests/playable.json` `quests`, then recompute `order`, `needsTestGrant` and `prerequisitesInList`.
   - Leave out 66846 and 66957 until their reward consumers exist (decision below).
   - Leave `register.json` in the patch unchanged; check_defs pins its bytes.
   - **Do not run `work/e24/quest-tools/merge_install.py` as-is.** It takes no lane register as input. It merges only E24's own `out/playable.json` (122 quests) with the backup `out/playable.installed-before-e24.json` (32 quests). Measured against the installed list (187), it would drop 64 installed quests. The lane's STATUS recommends it; that advice is out of date.
   - Merge order between the 2.0 side lanes (WAVE4-SUMMARY): side-thanalan, then side-shroud, then side-north, then side-lanoscea. side-thanalan's READY gives the same manual steps: merge the definition, copy the scene, add it to the playable list in order.
2. Copy `scenes/*.json` to `data/original-client/quests/scenes/` (none of these ids exist there today).
3. Front switch `OF_QUEST_ALLOW_HANDOVER=1` for the hand-over quests 66470 and 66532, and for 66957 once it is merged.
4. Mind the 14 chain-blocked quests: their previous quest is held or not playable (REVIEW fix 3, listed below).

## Switch
None of its own: inert by construction. Hand-over steps need `OF_QUEST_ALLOW_HANDOVER=1`. Scene flow needs `OF_SCENES_NEW=1` (STATUS).

## Playable after integration
**5 playable, out of 19 merged (21 registrable).** Reachability recomputed transitively against the current playable.json (187 quests) gives 7, the same 7 as Codex's verified.json. Two of those 7 are held back for missing reward consumers (below).
- Free now:
  - 66454 空腹的對龍弩砲
  - 66465 古板的神殿騎士
  - 66470 獄中的異端 (hand-over)
  - 66526 聖寇伊納克財團
  - 66528 可恨的駿鷹 (kill 駿鷹)
  - 66846 冬日的活動
  - 66957 身著幻影的男人 (hand-over)
- Chain-blocked, missing previous quest in brackets:
  - 66431 (66430), 66435 (66426), 66436 (66435), 66441 (66440), 66449 (66448), 66466 (66464), 66468 (66467)
  - 66482 (66477), 66483 (66482), 66532 (66527), 66534 (66525), 66739 (66738), 67017 (70058), 67094 (66235)
- **Decision: hold 66846 and 66957 (REWARD-UNSERVED).** The turn-in (`RunService.Quests.cs:174-235`) pays only gil, fixed and optional items, and EXP. It then adds the quest to `Career.RewardedQuestIds`, so a later grant is never paid. Neither src/ nor the quest data path has an emote or GeneralAction reward consumer.
  - 66846 冬日的活動 would complete without its emote reward 投擲 (Emote 85).
  - 66957 身著幻影的男人 would complete without 武具投影 / 投影範本 (GeneralAction 22/25). That grant is open-glamour's UnlockLink 15 via ACS 41, which has no hook yet.
  - This matches side-lanoscea (REWARD-UNSERVED goes to conditional) and open-glamour (`offer:false`).
  - Merge them once a consumer exists. A consumer derived from completion records (the kind proposed in work/codex/hw-base/emote-proof) would also make an early completion safe.
  - The 5 that remain playable: 66454, 66465, 66470 (hand-over), 66526, 66528.
- Each quest still needs one live run. Nothing was played. Shortest checks from STATUS:
  - 66454 at 巨龍首營地: accept and report.
  - 66528 at 聖寇伊納克調查地: kill 駿鷹 and read the nameplate and counter.
  - Report-scene NpcTrade carrier (M2): 66431, 66435, 66441, 66449, 66468, 66534, 67017.

## Checks run (scratch outside the repo, venv python -I -B -X utf8, `--repo D:/Download/remake` read-only)
| Check | Result |
|---|---|
| `git apply --check` of the original, the Codex and the FINAL patch from the repo root | OK, OK, OK |
| Byte compare: our 112-file apply vs Codex 100-file apply | 100 shared files identical; 12 only in ours (builder, pipeline, checker, test) |
| `check_defs.py` on the FINAL apply (no builder or pipeline present) | 0 issues; inventory 91, defined 76, registrable 21, held 55, overlap 15 |
| Same, after commit and re-checkout with core.autocrlf=true | 0 issues |
| `test_check_defs.py` (E27SN_REPO=repo) on the FINAL apply | 22/22 OK |
| `FINAL/tools/build_defs.py --repo --tc --work --out` (reads TC sheets read-only) | 100 JSON byte-identical to the patch |
| Reachability recomputed against the current playable.json | 7 of 21 |

Not run: client, front, any server, dotnet, `tools/job_audit/check_enemy_names.py` (kill names are checked by check_defs against BNpcName).

## Conflicts with other lanes
- No `register.json` in `work/e27/lanes/*` (including `FINAL/`) registers any of the 76 ids.
- **open-glamour** `FINAL/register.json` lists 66957 and 66958 (`offer:false`, a dossier, no definition file). This is a real conflict on 66957: open-glamour owns its reward (the glamour unlock). That is why 66957 is held here until open-glamour's grant hook lands. The reasons the two lanes give also differ:
  - open-glamour marks them "territory-156-npcs-not-served", from `data/territories/served-index.json` `npcs:false`.
  - That flag is false for every territory here, including 155 and 128, which already issue 15 and 10 playable quests. The front places NPCs from `data/original-client/npcs/<T>.json` (bridge_front.py:818, event_flow.py:301), and `npcs/156.json` holds 維斯卡德 1006969.
  - So that blocker looks stale. This is INFERRED from code, not measured live.
  - 66958 stays held here (class-category-unmodelled).
- **blk-exp-route** (new, 22:41) `exp-route.json` names some of these quests as EXP sources in route gates (`closedBy` side-quest). That is a dependency, not a definition: its patch adds only `data/original-client/progression/e27-blk-exp-route/`.
- The 15 overlap ids (gap-unlock-1, gap-unlock-2, gap-data-2) have no file here. check_defs re-verifies them against those lanes' folders: 0 issues.
- The side-lanoscea, side-shroud and side-thanalan quests name 67017, 66441 and 66454 as prerequisites only.
