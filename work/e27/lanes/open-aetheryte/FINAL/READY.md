# READY: open-aetheryte (2026-12-12, checked at HEAD 147766fd and 26eea7f6)

Engineering checks only. Nothing was played in the client, and no server or game was started.

1. **Verdict: ready-data-only.** The lane adds an inert attunement table plus its builder, checker and tests. Nothing in src/ or work/original-client-run reads it, and the test `Inert` asserts this.

2. **Codex version: merged** (work/codex/takeover2/open-aetheryte/replacement.patch). Decision per item:
   - **attunement-table.json: take Codex's version.** Codex's table is the same as ours with a trailing newline added. Our relocated builder now writes the newline too, and its output is byte-identical to Codex's file (cmp). I verified Codex's counts (68 rows, 45 placed, 27 teleport-listed, 41 shards, 23 gaps, 10 of them without arrival) against our rebuild from repo data.
   - **register.json: merged.** I took Codex's expanded JSON layout, kept `checks`/`tools` pointing to the relocated tools, and added `enabled:false` and an `open` list. Codex had emptied `checks`, which leaves no way to verify the data.
   - **Builder and checker: keep ours, relocated.** Codex dropped them because the checker imports the builder. Importing the read-only builder is how the "table is current" check works, so that is not a defect. The real defect was that the .py files sat under data/. They now live in tools/e27_open_aetheryte/.

3. **Own review** (there was no REVIEW.md, and the WAVE2 fix text was truncated):
   - The patch applies cleanly and adds new files only.
   - It is inert and default-off.
   - It contains no network or process code. The only absolute path is the read-only TC install, which is the repo convention.
   - Names are verbatim against the TC sheets. All 68 rows match the TC Aetheryte → PlaceName sheets, including aethernetName and territory. The rule: a shard whose PlaceName is empty takes its AethernetName PlaceName, as travel/aetherytes.json does. Spot-checks:
     - 2 格里達尼亞新街 / 乙太之光廣場（冒險者行會/木工師行會/雙蛇黨） t132
     - 8 利姆薩・羅敏薩下層甲板 / 乙太之光廣場 t129
     - 21 藍霧營地 t147
     - 52 盛夏農莊 t134
     - 11 太陽海岸 t137
     - 5 石場水車 t153
     - 25 弓術士行會前 t132
     - 36 採掘師行會前（天青鬥場） t131
     - 39 納爾之門（中薩納蘭北方面） t141
     - 54 白狼門（中央林區西側方面） t148
     - 93 利姆薩・羅敏薩飛艇坪 t128
     - 34 咒術士行會前 t130
   - The Aetheryte column positions (14 PlaceName, 15 AethernetName, 16 Territory) are INFERRED from row 2 and labelled as such in the checker.
   - Nothing is invented: every value is a join of existing repo data.
   - Fixes made:
     - Moved the tools out of data/.
     - Removed the hard-coded "7 checks" and closed the file handles.
     - Added the TC sheet name check and a counts-consistency check.
     - Changed the gap check to require gaps to be exactly the rows without placement or arrival.
     - Added `test_open_aetheryte.py` with 12 cases, 8 of them negative mutations, each asserting its own error.

4. **Files the patch adds** (`FINAL/open-aetheryte-FINAL.patch`, sha256 28cb02e357ba3101c462a1837cde10b75c735e03daf5dfd892ac31f7db573a4c, LF, 5 new files):
   - data/original-client/e27-open-aetheryte/attunement-table.json
   - data/original-client/e27-open-aetheryte/register.json (copy in FINAL/register.json)
   - tools/e27_open_aetheryte/build_attunement_table.py
   - tools/e27_open_aetheryte/check_open_aetheryte.py
   - tools/e27_open_aetheryte/test_open_aetheryte.py

5. **Hooks: none.** The table is reference data. The server already serves attunement and teleport: RunService.Travel.cs, TravelHost.cs, the event_flow.py attune handler, and travel/aetherytes.json. Wiring the 23 gap rows needs placement data, not code.

6. **Switch: none.**

7. **Playable after integration: 0.** This is a data table.
   - The 45 placed rows are already attunable through the existing handler. The table adds no new behaviour.
   - Rows without placement: 16 瞭望陣營地, shards 31, 32, 38-40, 45, 46, 54, 88, 93-95.
   - Rows without placement or arrival: 55 狼獄停船場, 62 金碟遊樂園, 63-69, 89. These need placement extraction for their layers.
   - Still needs live measurement:
     - which quest grants UnlockLink 4 (Teleport) and 1 (Return); the project grants both at login;
     - the teleport fee formula (GetTeleportCost untraced);
     - whether attuning a main aetheryte also attunes its shards;
     - the aethernet menu list, favourites (ACS 508) and the free-teleport slots.

8. **Checks run** (fresh apply of the FINAL patch into an empty scratch git directory, autocrlf off; venv python -I -B -X utf8; REPO_ROOT = the repo):
   - `git apply --check` from the repo root: OK at both heads.
   - `check_open_aetheryte.py`: TC names verbatim for 68 rows, counts {rows 68, withPlacement 45, teleportListed 27, shards 41, gaps 23}, 0 errors.
   - `test_open_aetheryte.py`: 12 tests OK.
   - The builder rebuild is byte-identical to the shipped table, and to Codex's.
   - Not run: .NET (no C#), the game, any server, run-suites.

9. **Conflicts with other lanes:** no register.json or patch outside this lane names e27-open-aetheryte, e27_open_aetheryte or attunement-table.
   - sys-teleport adds only data/original-client/e27-sys-teleport/*.
   - wire-teleport adds TeleportWire.cs and e27_teleport_wire*.py and uses the server's existing Attuned set. This table is an independent reference, and no ids are defined twice.
   - Do not apply Codex's replacement.patch together with this patch: both add the same two data paths.
