# doh-BTN READY (2026-12-12)

**Verdict: ready-data-only** (inert data + tools; nothing becomes playable until gates G1/G2/G4/G5 are closed by the integrator; not claimed playable).

## Version chosen
Codex takeover2 version (work/codex/takeover2/doh-BTN) used as the base: yes. Per fix:
- Hard-coded install paths in `_sheets.py`: MERGED. Codex made `E27_EXD`/`E27_SCHEMA` mandatory (fails if unset); FINAL takes the env override but falls back to the documented read-only install folder when unset (blank counts as unset), so the checker still runs with no setup.
- `if __name__ == "__main__"` guards in `build_btn.py` / `check_btn.py` (import-safe): TAKEN from Codex (AST-equal to ours, verified by running both).
- Codex normalised the data files to LF (repo convention is LF: `git ls-files --eol` shows i/lf w/lf). Our original patch contained CRLF; KEPT Codex's LF. Because `build_btn.py` wrote CRLF on Windows (and `check_btn.py` byte-compared), the byte-compare fails on an LF checkout (found: it failed in a scratch repo with autocrlf=false). FINAL: builder writes `newline='\n'`, checker compares with CRLF->LF normalised. (own fix)
- New (own, MEASURED cross-check): `tests/e27-doh-BTN/check_btn_trade.py` compares the hand-over counts of all 13 definitions with the decoded Lua trade rows (`data/story/scenes/<id>.json` hooks.GetNpcTradeItemInfo) and the item names with `data/original-client/items/items.json`. Result: all 11 RITEM counts equal the Lua rows (乳膠 10, 楓樹樹汁 10, 烏鴉之羽 10, 馬鬱蘭 10, 1級碳化黑暗物質 15, 甘菊 15, 鱷梨 15, 月桂 20, 櫛瓜 20, 槲寄生 20, 雲杉原木 3); NQ-or-HQ flag false everywhere; the two-trade-scene quests (65546, 65547) use the same RITEM0 and count in both trades. This turns STATUS gate G3 "count is text-parsed" into MEASURED (client-lua-static); the in-client NpcTrade window behaviour is still unmeasured. The patch itself was updated to match: `build_btn.py` now reads the Lua trade rows, fails if they differ from the journal text, writes `countBasis`/`luaTradeRows` into the 11 quest files and the G3 gate text in `register.json` now says MEASURED (regenerated, byte-identical check passes).

## Files the patch adds (19, all new, nothing edited) - `FINAL/doh-BTN.patch`
- `data/original-client/quests/e27-doh-BTN/{65729,65539,65744,65540,65541,65542,65543,65544,65545,65546,65547,65548,65549}.json`, `register.json`, `codex-gathering-crosscheck.json`
- `tools/e27-doh-BTN/{build_btn.py,_sheets.py}`
- `tests/e27-doh-BTN/{check_btn.py,check_btn_trade.py}`
(STATUS said 18; the 19th is `check_btn_trade.py`.)

## Hooks / switch
- Hooks the integrator must add: none are in the patch (no HOOKS.md; nothing reads the files). To make anything playable: G1 `ClientQuests.ClassJobIds`/`CategoryJobs` must learn BTN=17 / 園藝師 (the adapt-crafting-gathering lane's HOOKS A1/A2 is the same edit for all 11 crafter/gatherer classes: take that one, do not add a second), G2 scene->step map (scene_mapper) for these 13, G4 a gathering supply, G5 `OF_QUEST_ALLOW_HANDOVER=1`.
- Switch name: none (inert). register.json: `defaultOff:true`, all 13 `registerNow:false`.

## Quests / items it would make playable, and what each still needs
Currently playable after integration of the patch alone: **0**. Data-ready candidates (all capabilities in the served set {guild-join, scene-zone-move, hand-over, cutscene}, re-verified at HEAD 147766fd against ClientQuests.cs:105 and event_flow.py:376): 11 = 65729, 65539, 65744, 65540, 65541, 65542, 65543, 65544, 65545, 65546, 65548 ("servedOnly"). Not served-only: 65547 (event item 特製香燴時蔬 2000569), 65549 (cutscene NCUT_EVENT_001 + EObj 2001899 + event item).
Each still needs: G1 class model (BTN level/exp), G2 scene map, a way to hold the item (gathering node: Codex gathering pack covers only 乳膠 in its 2 sample nodes; the other 10 items have no node in the pack; or a vendor: 乳膠/楓樹樹汁/烏鴉之羽 have gil shops), a live measurement of the NpcTrade window/answer and of the class-change flow (guild-join return value 6 for 園藝師, 1905 gear set unlock).

## Checks run (scratch skeleton outside the repo, FINAL patch really applied)
- `git apply --check` from repo root at HEAD 147766fd: OK (19 new files).
- `check_btn.py`: ALL PASS (80 PASS lines incl. regenerate-equals-committed, 13 quest names/levels vs data/story, RITEM ids, capability consistency, Codex pack crosscheck 0 mismatches / 3 points).
- `check_btn_trade.py`: ALL PASS (46 PASS lines).
- Spot-check vs independent index `items.json`: 11 of 11 quest item names verbatim (乳膠, 楓樹樹汁, 烏鴉之羽, 馬鬱蘭, 1級碳化黑暗物質, 甘菊, 鱷梨, 月桂, 櫛瓜, 槲寄生, 雲杉原木); 13 of 13 quest names vs data/story/quests (check_btn). Direct Item-sheet read (tools/job_audit/local_excel): 10 random (seed 27) of the 63 (id, name) pairs in the lane files, 0 mismatches. Not run: .NET, client, server.

## Conflicts with other lanes (see end of this file for scan result)
- Path collision: none. All 11 doh-* FINAL patches (ALC ARM BSM BTN CRP CUL FSH GSM LTW MIN WVR) were applied one after another in an empty scratch repo: all apply, no shared path.
- id overlap, data only, no register collision: `adapt-crafting-gathering` (stage1.json lists 65729/65539/65744/65540/65541 with the same item/count: 5509x10, 5498x10, 5352x10, compared). Its HOOKS A-reg says to register the guild-join/talk pair (65729/65539) from this lane's definitions, so use this lane's register.json for them; do not register the same id from two lanes. `side-shroud` lists all 13 BTN ids under `inventory.json` key `outOfLane` and `side-lanoscea` lists 65729 in its register as a reference; neither defines a file for these ids (checked: no `<id>.json` of a doh id in either patch). Loose register.json files of other lanes: no BTN id. `c5-sys-fishing` / `doh-MIN` / `doh-FSH`: no BTN id.
- Hook overlap: G1 equals adapt-crafting-gathering HOOKS A1/A2 (one edit serves all 11 classes).
- Remaining OPEN for BTN: item supply (G4: needs gathering wire + a Botanist node source for 10 of 11 items), EXP amounts (ParamGrow), 65549 EObj 2001899 has an empty name, real scene numbers (G2).
