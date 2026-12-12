# READY leve

**Verdict: ready-data-only** (inert battle-leve dossier; register `enabled:false`, `capabilities: []`, `openLeves: []`; 0 leves become playable).

**Codex version (work/codex/takeover2/leve/replacement.patch): merged.** Ours is kept as the base.
- **JSON data: identical.** Codex's pin `dda62b33…` equals the LF SHA-256 of our leve-0001.patch at a071209f and now. Its battle-leves.json, levemetes.json and register.json are parsed-equal to ours. Nothing to choose.
- **check_e27_leve.py: ours kept.** It is the only check that re-reads the installed TC Leve, BattleLeve, BNpcName, Level, LeveRewardItem and BattleLeveRule sheets (7,913 comparisons). Codex's verify.py checks names only against a dictionary built from the same JSON, so it cannot detect a sheet mismatch.
- **build_e27_leve.py: Codex's call taken. It is dropped from the patch.** It reads `work/lane-leves/leves.json`, which is git-ignored (.gitignore `/work/**/*.json`), so a clean checkout cannot run it. It stays at `work/e27/lanes/leve/stage/data/original-client/e27-leve/build_e27_leve.py` for provenance.

**REVIEW fixes:**
1. **External dependencies.** The checker needs only tracked files: tools/story/_msq_schema.py, work/lane-leves/schemas/*.yml (43 tracked), tools/engine_route/town_schemas/Level.yml and docs/MASTER-SPEC-V3.1.md (repo-root marker), plus the installed TC EXD. A run on a `git archive HEAD` tree passed. The builder dependency was resolved by dropping it from the patch, as above. Its second input, open-levequest/stage/.../arr-battle-leves-lv1-15.json, is tracked.
2. **Name mutation on a monster slot.** In a scratch copy, leve 501 slot 0 (BNpcName 198, slotKind monster) had its displayName changed. The checker reported `checks: 7913, failures: 1` with `FAIL displayed name verbatim 501/0`, rc=1. Caught.
3. **TC_EXD default.** The checker now accepts `E27_TC_EXD`, the same name as the class lanes, then `TC_EXD`, then the installed default path, with a comment.

**Regenerated against current HEAD:** the builder was run in scratch with HEAD inputs plus a copy of the local leves.json (sha256 9cc0afcd…). battle-leves.json and levemetes.json came out byte-identical to the patch.

**Files the patch adds** (FINAL/leve.patch, 4 new files; `git apply --check` from the repo root OK at HEAD 26eea7f6):
- data/original-client/e27-leve/battle-leves.json
- data/original-client/e27-leve/levemetes.json
- data/original-client/e27-leve/register.json
- data/original-client/e27-leve/check_e27_leve.py

**Hooks the integrator must add:** none. **Switch name:** none. Nothing reads the folder (`git grep e27-leve HEAD -- src tools work/original-client-run` gives 0 hits).

**Leves it would make playable after integration: 0** (191 battle leves catalogued, all closed). Each needs:
- the levemete window packet (LeveWork[16], allowances);
- the BattleLeveDirector 0x8001 InitDirector/DirectorVars chain, which is unmeasured;
- Journal accept/start/abandon client opcodes;
- a run controller with per-slot spawns, a timer and the reward menu.

Data gaps:
- 121 leves have at least one slot with no spawn evidence. Only 36 have A/B evidence on every slot, and those are still candidate data, not 7.3 truth.
- 153 leves need rule mechanics: Pursuit, Search, Conciliate, Round, Guide, Detect, Orb and Hunt.
- ExpReward is 0 on all rows (EXP formula OPEN).
- Levemetes 1003888 and 1011208 are not in the client layout.

Shortest live measurements (from STATUS): talk to one levemete and capture the window fill packet; journal start with 0x8001 InitDirector; the EXP shown for one leve (e.g. 541).

**Checks run (scratch git tree from `git archive HEAD`, FINAL patch really applied):**
- `REPO_ROOT=. work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/e27-leve/check_e27_leve.py` → `checks: 7913, failures: 0`. Passed with both core.autocrlf=false and true.
- The monster-slot mutation in fix 2 failed as expected.
- Independent TC BNpcName spot-check: 12 random slots, 0 mismatches (e.g. 176 雌覓食羚羊, 182 殭屍守衛, 479 品行端正的伽特里克斯, 1032 壤殼蟹, 1059 芳香鬃 艾・巴恩妲拉, 1749 汽油彈怪).
- Not run: dotnet, server, client, check_enemy_names.py (no leve registered). These are engineering checks only.

**Conflicts with other lanes:**
- No path collision. Other leve data lives in e27-sys-leves, e27-open-levequest and e27-leve, and no other lane patch writes data/original-client/e27-leve/.
- c5-sys-leves/FINAL (switch `OF_E27_LEVES`) also ships 191 battle leves and 20 levemetes in leve-journal.json.
- open-levequest/FINAL ships 88 Lv1-15 battle leves. These are exactly this lane's `overlap.inOpenLevequestLv1to15` rows. It also ships 53 levemetes and the 16 unlock quests.
- The integrator should pick one battle-leve data source per field. This lane alone adds per-slot spawn evidence tiers, LeveRewardItem groups with probabilities and per-levemete leve lists. Unlock quests belong to open-levequest; journal rules belong to c5-sys-leves.
- c5-sys-fates: FATEs are not covered here.
