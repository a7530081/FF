# READY: open-grand-company (2026-12-12, HEAD 147766fd)

## Verdict
**ready-data-only.** Inert table, a pure rules module and a checker. Nothing in src/ or the front imports them (the checker asserts it). It is the single GC rule set: c5-sys-grand-company imports `gc_rules.py` from this folder, so this patch must be integrated before that lane.

## Codex version
**None.** `work/codex/takeover2/open-grand-company/` does not exist. (Codex's company.py is judged only inside the sys-grand-company wave; not part of this lane.)

## Fixes applied
None needed (REVIEW verdict integrate). Optional notes kept: ranks 10-19 cost 0 (3.0+ out of scope); the enlistment effect of 66219-21 is INFERRED and labelled; the promotion-cost basis is OPEN and `gc_rules` refuses to guess (basis is a required argument). The builder's install path (build_gc_table.py:13) is repo convention and left. Patch re-verified as LF.

## Files the patch adds (5 new, edits nothing)
`FINAL/open-grand-company.patch`, SHA-256 4a9407a6b5db93845f7e36e15ce03c66a9b25ff7728c4564a9bf54c41619b495:
- data/original-client/e27-open-grand-company/build_gc_table.py
- data/original-client/e27-open-grand-company/check_open_grand_company.py
- data/original-client/e27-open-grand-company/gc-table.json
- data/original-client/e27-open-grand-company/gc_rules.py
- data/original-client/e27-open-grand-company/register.json (copy in FINAL/register.json)

## Hooks the integrator must add
None. No HOOKS.md. The public functions of gc_rules.py (new_state, enlist, seal_cap, add_seals, promotion_quest, promotion_cost, can_promote, promote, rank_name, ENLIST_QUESTS) and the folder name are the contract used by c5-sys-grand-company (register `rulesDir`); do not rename.

## Switch
None. register.json suggests `OF_GC` (not created), `defaultEnabled:false`.

## Playable after integration
**0 now.** Would unlock 6 quests with capabilities: enlistment 66219/66220/66221 (servable with a test grant today, tier B) and 66216/66217/66218 (need the quest-battle capability plus scene-zone-move); the 24 GC-gated quests need Quest.GrandCompany/GrandCompanyRank evaluation. Still needed: per-character GC state in the store, the GrandCompanyInfo opcode (not in the TC 7.3 opcode list), seal container slot for items 20/21/22, GCShopItem list (sheet not in named_tables), CustomTalk 720969/720971 menus (Lua bytecode undecoded). Live measurement: which packet makes GC/rank appear after 66219-21 and whether the first rank is 1; promotion-cost basis (rank left versus rank reached).

## Checks run (scratch apply with autocrlf off, outside the repo; venv python -I -B -X utf8)
- `git apply --check` from the repo root at HEAD: OK.
- Real apply in an empty scratch directory: OK; `check_open_grand_company.py` with REPO_ROOT=repo: OK 30 checks.
- Rebuild with TC_EXD sheets: `gc-table.json` identical to the committed one (after removing CR; the builder writes CRLF on Windows).
- Independent spot-check against the TC sheets, 75 names: 6 GC NPCs (ENpcResident, e.g. 雙蛇黨人事負責人 1002394), 12 gated quests (Quest sheet, e.g. 66664 來自北方的協助請求（黑渦團）), and every named rank of GCRankLimsa/Gridania/Uldah MaleText (incl. 提督, 蛇將, 鬥聖): 75 of 75 verbatim. This also closes the REVIEW remark that 蛇將/鬥聖 had not been re-read.
- Not run: .NET, game, any server.

## Conflicts with other lanes
No shared id in any register.json. Quests 66047/66216/66217/66218/66664-66669 have definition files in gap-data-1/3/4, gap-order-4/5, gap-unlock-1/2 (different folders; this lane defines no quest). gap-unlock-2 already cites this lane's gc-table gcGatedQuests. c5-sys-grand-company depends on this patch. open-chocobo (66236-8) will need gc_rules ranks. No path collision.
