# c5-sys-chocobo-companion STATUS (2026-12-12)

Patch: `c5-sys-chocobo-companion-0001.patch` (6 NEW files; `git apply --check` from the repo root = OK, writes nothing). Staged copy in `stage/`,
rebuilt by `make_patch.py`. Hooks: `HOOKS.md` (3 one-line additions to Program.cs; none in the front). Scratch-only harness: `harness/`.
Nothing in the main tree was touched. No game, server, listener or e14 suite was started. Engineering checks only; nothing was seen in the client.

## Which version (one rule set)
- Codex `work/codex/systems/solo-round1/buddy/` (task25-coverage.md row 4 「陸行鳥夥伴與運輸」): judged **要改** and NOT used as code.
  `ChocoboTravel` mixes porter fares with the companion, its route set/arrival and `train(exp)` flat-exp rule have no local source, it puts
  files under `proposals/systems/` outside our layout, and its "summon and ride are exclusive" claim is not in any local data (OPEN). Kept from it:
  only the idea that one event is credited once (not needed yet, since exp gain is OPEN). Its sample rows (ChocoboTaxi 1-3) are porter data,
  already covered by `work/e27/lanes/open-chocobo` porters.json.
- `work/e27/lanes/open-chocobo`: data only (quest gaps, porters, raw Buddy* dump), no companion rules. Kept as the evidence dump; this lane's
  `companion-rules.json` is the ONE rule set, and `e27_chocobo_companion_check.py` cross-checks it against open-chocobo's `buddy-sheets.json` when present.
  No other lane (sys-*, wire-*, job-*, duty*) covers the companion.

## Decisions per item
| # | item | decision | reason |
|---|---|---|---|
| 1 | Summon item 4868 基沙爾野菜 answered by a host rule (unlock quest, duty, party, duration) | 接 (default-off, always refuses) | Item/ItemAction rows MEASURED; the rule is computed and logged, but the answer stays a refusal because the spawn packets are OPEN, so no greens are consumed for an invisible bird |
| 2 | Duration 30 min per use, stacking capped at 2x | 接 (rule only) | numbers from the MEASURED Item 4868 text; formula INFERRED (same shape as the front's food rule) |
| 3 | Unlock = quest 66698 可靠的搭檔 completed | 接 (rule only) | Quest row MEASURED; unlock meaning INFERRED (HOWTO_BUDDY_SUMMON in that quest, open-chocobo STATUS); quest itself is not playable yet |
| 4 | BuddyAction commands 離開/跟隨/自由戰術/防護戰術/進攻戰術/治療戰術 (rows 2-7, ids 901-906) | 要改 → state rule only, no wire | names/ids MEASURED; the client request packet for a BuddyAction is not in our docs (OPEN-2); whether 離開 keeps remaining time is OPEN (here: cleared) |
| 5 | Rank table BuddyRank (21 rows) | 先留 (lookup only) | values MEASURED, meaning INFERRED; exp gain per kill, rank cap items and skill points OPEN |
| 6 | BuddySkill (10 rows, Action names e.g. 陸行鳥強擊) | 先留 | rows MEASURED; branch/column meaning OPEN; companion AI/actions need the spawn first |
| 7 | Companion spawn, owner binding, timer display, party row | 先留 | Kawari reference only (ACS 253 / NpcSpawn subkind 3 / ACS 264, docs/claude/research/07-shops-hp-party.md:51); not in docs/original-client-*-packets.md |
| 8 | Barding (BuddyEquip 112 rows) | 先留 | Mount 814 carries buddy equipment u32 x3 (MEASURED layout, travel-packets.md:92) but the companion actor path is OPEN |
| 9 | Chocobo porter / fares (Codex "運輸") | 先留, belongs to open-chocobo | porter handler kind ChocoboTaxiStand unserved; not this lane |
| 10 | Codex buddy.patch | 要改 (not merged) | see above |

## Switches
- `OF_E27_CHOCOBO_COMPANION=1` (host, read once in `ChocoboCompanion.Attach`); default off = null field, every hook skipped.
- `ChocoboCompanion.SpawnWired` = false (code constant): even with the switch on, every 4868 use is refused (`e27-chocobo-spawn-open` or a rule reason).
- Data files carry `enabled:false`; nothing edits item-actions.json, playable.json or any shared list.

## Owner decisions (conservative default taken)
- D1: no summon inside a duty (default: refused `in-duty`; INFERRED from the original, not measured here).
- D2: no summon while recruited NPC allies are present (`wantAllies`), so the companion never stacks on a recruited party (default: refused `party-recruited`).
  The original lets a chocobo fill a light-party slot; with recruited parties this needs the owner's choice.
- D3: 離開 clears the remaining time (OPEN in the original).

## Evidence
- MEASURED (TC sheets via tools/job_audit/local_excel.py, read-only): Item 4868 Name 基沙爾野菜, Description 「…召喚搭檔持續時間：30分持續時間最多可疊加延長2倍」,
  ItemAction 309, CastTimeSeconds 1; ItemAction 309 Column0 851, Column1 1; Quest 66698 Column0 可靠的搭檔; BuddyAction rows 2-7; BuddyRank rows 0-20;
  BuddySkill rows 1-10 + Action 71-88 / 817-828 names. data/original-client/items/item-actions.json has no 4868 row (switch-off path refuses).
- MEASURED (docs): 473 layout docs/original-client-inventory-packets.md §3.2 + e3_exp.decode_action; refusal ACS 700 bridge_front.py r_item_result; anchors in Program.cs (HOOKS.md).
- INFERRED: duration formula, unlock meaning, column meanings, D1.
- OPEN: OPEN-1 spawn packets; OPEN-2 BuddyAction request; OPEN-3 exp gain/rank caps; OPEN-4 summon in a full/recruited party; OPEN-5 stance right after summon.

## What I ran (scratch C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/c5, outside the repo)
- `git apply --check` (repo root) OK; applied in a scratch tree with copies of e3_exp.py, item-actions.json, tools/job_audit, schemas_expanded.
- `e27_chocobo_companion_replay.py` → PASS (473 → item-use → ACS 700, 4 host cases).
- `e27_chocobo_companion_check.py` → PASS (TC sheets re-read; second run PASS with open-chocobo buddy-sheets.json cross-check).
- Harness (`harness/*.txt`, net8.0, TreatWarningsAsErrors, dotnet from work/engine_route with the private env and --artifacts-path) → PASS SelfCheck + 4 fixture cases, Attach null with switch unset/without data.
- `git archive HEAD src` into scratch + patch + `harness/apply_hooks.py` + `dotnet build Reimagined.OriginalFront.csproj` → 建置成功 (build OK with all 3 hooks).

## Shortest live measurement for the unresolved items
- OPEN-1: in a field with the switch on, test aid only: send NpcSpawn kind 2 subkind 3 owned by the player + ACS 253 {1, remaining} + ACS 264 {npc id, 4}
  (Kawari recipe), then check whether the chocobo appears, follows, and whether the companion hotbar/timer shows. Record frames; then wire `SpawnWired`.
- OPEN-2: with a companion out, click 跟隨 in the companion action list and capture the client's ActionRequest (473 type byte and action id).
- OPEN-3/4: retail references (Gamer Escape / 灰機 Wiki) for exp per kill and party limits, then recheck in the client.
