# E27 lane c5-ew-optional: Endwalker (曉月之終途, Quest.Expansion=4) named non-main quests

Engineering data only. Nothing was played in the original client; no game, server, listener or .NET build was started; no git write; main tree untouched (only this folder was written). Labels: MEASURED (sheet row / file / command output), INFERRED, OPEN.

## Result
| Item | Value |
|---|---|
| Patch | `c5-ew-optional-0001.patch`: 174 NEW files under `data/original-client/quests/e27-ew-optional/` (170 definitions `<id>.json`, `register.json`, `inventory.json`, `build_ew_optional.py`, `check_ew_optional.py`); modifies nothing, no HOOKS.md |
| `git apply --check` | passes from the repo root at HEAD bbd47b43 (last step) |
| Decisions (170 quests, 28 genres) | **接 3** (70200, 70201, 70185) / **要改 66** / **先留 101** |
| Zone side quests (genres 130-145, 233 quests) | classified with the same rules, summary only (`register.json` zoneSideSummary): 0 registrable, 26 blocked by territory alone, no definitions written |
| Switches | none; the folder is inert (`enabled:false live:false`, every definition `enabled:false clientEvidenceComplete:false`); nothing in `src/`, `tools/`, `work/original-client-run/` names `e27-ew-optional` |

## One version (Codex vs this lane)
Codex proposal `work/codex/ew-base/optional-quests/` (STATUS, inventory.json key `new`: 505 ids) is a CLUE only. This lane re-derived the id set from the Quest sheet (Expansion=4, named, no ScenarioTree row) and took the 170 in the genres below. All 505 clue ids lie in Expansion 4 (MEASURED); the 335 not defined here are accounted for exactly: 102 beast-tribe quests (genres 67-72, owned by `c5-sys-beast-tribes`), 233 zone side quests (summary only). The 12 job-quest rows (genres 191/192, new jobs) are not in Codex's 505 either and belong to job lanes. 517 named non-tree Expansion-4 rows = 505 + 12. Codex's own rules/pass counts were not used. Rule set = the same as `x-ew-4` / `x-hw-3` / `c5-hw-optional` (builder adapted from c5-hw-optional's stage builder, one rule set): register only if every territory has NPC data and every NPC target is an exact base+instance, every capability is in FrontServedCapabilities (guild-join, scene-zone-move, hand-over, cutscene; read from `src/Reimagined.Runs/ClientQuests.cs`), scene-map.json says complete with a basis other than inferred-order, no quest battle / duty / enemy / EObj / area / emote step, no untyped step. Overlap check: none of the 170 ids appears in any other lane's register.json / STATUS.md / HOOKS.md, in `data/original-client/quests/*.json` or in proposals (MEASURED by grep).

## Taken genres (id, name from JournalGenre sheet, quests, 接/要改/先留)
0 (blank name) 5: 0/5/0; 22 歐米茄時空狹縫外傳 2: 0/0/2; 28 萬魔殿 16: 0/3/13; 29 萬魔殿外傳 1: 0/0/1; 30 艾奧傑亞神話 10: 0/0/10; 76 各族盟友：曉月之章 2: 0/1/1; 79 嶄新的冒險外傳 2: 0/0/2; 83 希爾迪布蘭德歸來 10: 0/2/8; 84 曼德維爾武器 8: 0/6/2; 95 塔塔露的大繁榮商店 7: 0/2/5; 100 莫雯卓越工具 11: 0/10/1; 103 正統優雷卡 3: 2/0/1; 105 無人島開拓記 6: 0/0/6; 106 多變迷宮 6: 1/0/5; 107 宇宙探索：劇情任務 4: 0/0/4; 108 宇宙探索：支線任務 6: 0/3/3; 202-206 考古/天文/醫學/文化/乙太系任務 35: 0/26/9; 207 薩雷安魔法大學劇情任務 2: 0/1/1; 219-224 職能任務/職能劇情任務：曉月之章 34: 0/7/27 (219 防護 0/0/6, 220 治療 0/3/3, 221 近戰 0/1/5, 222 遠程物理 0/2/4, 223 遠程魔法 0/0/6, 224 劇情 0/1/3).
Category wording (feature unlock, raid chain, custom delivery, role quests, side chain) is only the sheet genre name; no meaning is invented. Names are verbatim from the sheet, including the private-use glyph U+E0BF prefix on 12 crafter/gatherer quests.

## Decisions
| # | Item | Decision | Reason / evidence |
|---|---|---|---|
| 1 | 70200 強梁霸道終滅亡, 70201 優雷卡的真相 (genre 103, Lv81) | 接 (draft register, needs predecessor) | MEASURED: territory 156 摩杜納 has NPC data; issuer/receiver 珂爾・拉布恩塔 ENpc 1044501 / 1044508 are exact base+instance; only capability = cutscene (NCUT_AKTKDD00120 id 3034, NCUT_AKTKDD00130 id 3035); scene-map complete (70200 `structure`, scene 2 unassigned; 70201 `speaker-join`, steps scenes 2-4, scene 5 unassigned); 70200 carries QuestParams UNLOCK_IMAGE_DD3_630_SHINSO 1161 (meaning OPEN, recorded, not applied). Predecessor 70199 is 先留 (eobj-interact, inferred order), so both are unreachable by normal play until 70199 is served or test-granted. |
| 2 | 70185 為了民眾與近鄰 (genre 106, Lv90) | 接 (draft register, needs predecessor) | MEASURED: issuer 珂珂蘇 1043777 at territory 130, receiver 1043778 at 131, both exact and with NPC data; cutscene NCUT_VVDNNM0010 (2940); `speaker-join`; reward 王冠蛋糕 x3 + gil. Predecessor 70182 is 先留 (territories 962/1069 unserved, eobj, duty), same unreachable caveat. |
| 3 | 66 quests 要改 | 要改 | no closed capability, no QB/duty; blocked only by data: 40 territory-not-served alone, 17 territory + scene dispatch open, 8 territory + inferred-order, 1 scene dispatch open only. They become 接 when the territory NPC data exists (top gaps: 962 舊薩雷安 59 quests, 963 拉札漢 37, 957 薩維奈島 15, 819 水晶都 13, 1025 萬魔殿正門 11, 956 迷津 10) and scene dispatch is determined. |
| 4 | 101 quests 先留 | 先留 | closed capability: eobj-interact 101, instance-duty 51, event-enemies 12, quest-battle 7 (counts overlap); also 3 non-NPC endpoints (70181, 70265, 70348), 13 enemy names unbound (BNpcName placement not found in the quest layer; never guessed), untyped steps. |
| 5 | Beast tribe quests genres 67-72 (102) | 先留 (owned elsewhere) | `c5-sys-beast-tribes` is the single rule set; not defined here. |
| 6 | Zone side quests 233 | 先留 (summary) | 26 blocked by territory only; classified in `register.json` zoneSideSummary by genre; definitions would need the same territory data first. |
| 7 | Pending unlock effects (duty unlock, UNLOCK_* params, system rewards) | recorded, not applied | `pendingEffects` per quest with MEASURED/INFERRED label; meaning OPEN. |

## Scene and capability facts (MEASURED from data/story/quests/scene-map.json via the builder)
Dispatch basis over the 170: structure 43, inferred-order 35, speaker-join 13, inferred-name 4, undetermined (complete=false) 75. Territories touched: 83 (register.json `territories`); with NPC data: 18 (the earlier-era cities, Mor Dhona etc.), none of the Endwalker-era territories (956-963, 1055, 1061, 1237, 1291 ...).

## What was run (all read-only; scratch outside the repo)
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_ew_optional.py --repo-root . --out <scratch> --head bbd47b43` twice: byte-identical output (`diff -rq` clean).
- `EWO_ROOT=<repo> EWO_DIR=<scratch data folder> ... check_ew_optional.py --selftest`: `check_ew_optional: 0 failures, 12 selftests caught` (re-derives the id set, names, levels, genres, previous lists, issuer/receiver names, territory-served claims against `data/original-client/npcs/`, scene-map facts, partition register/notRegistered, inertness, exact NPC instances, playable.json overlap; Quest.exh hash pinned to tools/story/tc-layout.json).
- `make_patch.py <scratch> <patch>` then `git apply --check` from the repo root: OK.
- Not run: .NET, any game or listener, run-suites.sh.
After applying: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-ew-optional/check_ew_optional.py --selftest`.

## OPEN and shortest live measurement
- Client behaviour of the 3 candidates is unmeasured. Shortest measurement: with a test grant of the predecessor (70199 or 70182), accept 70200 at 珂爾・拉布恩塔 (territory 156), watch which of scenes 0/1 plays and that the turn-in uses scene 3; for 70201 check scenes 2-4 per speaker and turn-in scene 6; for 70185 check accept 0/1, step scene 2, turn-in scene 4 (scene 3 unassigned in every case).
- Territory NPC data for 962/963/957/819/956 is the dominant blocker (157 of 170 quests); needs the existing territory tooling, no new scan.
- The meaning of UNLOCK_IMAGE_DD3_630_SHINSO 1161 (70200) is OPEN.

## Owner decisions (conservative default taken)
1. Whether the 3 候選 should be registered while their predecessors are closed: default = listed in `register[]` with `needsTestGrant`, not added to playable.json (integrator decides).
2. Cosmic Exploration (107/108), Island Sanctuary (105), Eureka (103), Variant (106) and Sarean faculty chains are system-dependent; default = definitions only, content closed until the owning system is served.
3. Role quests (219-224): default closed; 要改 rows need NPC data first.
