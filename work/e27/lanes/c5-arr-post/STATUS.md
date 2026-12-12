# E27 lane c5-arr-post: Codex arr-post against lanes msq2x-21-23 / msq2x-24-25 / msq2x-255

Engineering data only. Nothing was played in the client. No game, server or listener was started, and no git write was made. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN. Everything under work/codex is treated as proposal data. Every id, name and order taken from it was re-checked against the TC sheets and repo data.

## Result

- Scope: 80 quests, stations 142-221 of `data/original-client/quests/msq-arr.json` `convergenceSuffix`, from 66711 拂曉之所在 to 65964 希望的燈火.
- Same 80 ids in the same order on both sides (MEASURED): Codex `work/codex/arr-post/scope.json`, ordered by ScenarioTree Column6, equals msq-arr stations 142-221. The names in the table were read again from the Quest sheet and are identical.
- Reconciled status at HEAD:
  - 37 installed;
  - 4 registered by the owning lanes (69415 and 66993 in msq2x-21-23, 65588 in msq2x-24-25, 65963 in msq2x-255);
  - 39 OPEN, each with an exact blocker from its owning lane.
- Codex's missingFromDefault set (43) equals the 4 + 39 non-installed quests exactly (the checker verifies this).
- **There is no quest Codex covers that the lanes miss.** All 80 already have definitions-e25d records, and every quest that is safe to register already has a lane version. This lane therefore authors **no new quest definition**. `data/original-client/quests/e27-arr-post/` carries only the reconciled table (`stations.json`) and `register.json`, with `quests: []`.

## Decisions (接 / 要改 / 先留)

| # | Item | Decision | Reason |
|---|---|---|---|
| 1 | Station numbering / order | 接 msq-arr stations; the Codex ScenarioTree order is kept as a column | MEASURED: identical sequence (checker + test). |
| 2 | Overlap: msq2x-24-25 lists 180-221, msq2x-255 lists 206-221 | 接 **msq2x-255** for 206-221 and msq2x-24-25 for 180-205. One owner per station (`register.json` `owners`). | msq2x-255 is block-specific and carries the full coverage / event-order checks. In 206-221 the open and installed sets agree except for 65963 (MEASURED: `otherLanes` scan, single conflict). |
| 3 | 65963 漫長的慶功會: msq2x-24-25 OPEN (scene owners unknown), msq2x-255 registered with a remap | 接 msq2x-255; 要改 msq2x-24-25 (drop 65963 from its `open[]` at merge, `register.json` `superseded`) | msq2x-255 uses every decoded scene 0-12 exactly once and passes the IsAcceptEvent ascent rule. Scene 2 follows the accept chain 0→1→2 (cutscene 713/714 text). The YesNo No-path is pinned by a test. The remap stays INFERRED. 65962 is OPEN, so 65963 is reachable only with a test grant, which keeps the natural-play risk nil. **Owner decision** (listed below). |
| 4 | 69415, 66993: Codex 等實機 | 接 lane msq2x-21-23 (registered) | The lane grounds the scenes in speaker keys / define order (MEASURED-static, data/story/scenes). Codex gives only the generic "scene order" reason. |
| 5 | 65588: Codex OPEN "steps [2] have no scene mapping" | 接 lane msq2x-24-25 (registered) | The IsAcceptEvent branches (10) map 1:1 onto scenes 2-11 (MEASURED-static, gaiuse401 decode). |
| 6 | 66979: Codex 等實機 | 先留 OPEN (lane msq2x-21-23) | The seq 255 ToDo is 「對顫抖的男人做「安撫」的情感動作」 (definitions-e25d, MEASURED), an emote objective. Emote is not served, and the map contradicts the speaker keys. |
| 7 | 66996: Codex 等實機 | 先留 OPEN (lane msq2x-21-23) | Seq 2 deliver-item to 8 NPCs. HEAD `HandOver` advances on the first trade (ClientQuests.cs:561). `QuestTradeMulti.cs` / `trade-multi.json` are untracked working-tree files, not in HEAD (MEASURED: `git show HEAD:` count 0, `git status`). |
| 8 | 65614: Codex 等實機 | 先留 OPEN (lane msq2x-24-25) | Seq 3 has a YesNo scene 6 + cutscene scene 7 in one talk, and SEQ_4 is absent from IsAcceptEvent (lane, MEASURED-static). The YesNo rule matches item 3, but this quest has the extra SEQ_4 blocker. |
| 9 | 66711 拂曉之所在 (installed): Codex five-sages finds that HEAD ends seq 1 after the first of five talks | 要改 (rule), **not patched here**; Codex `FiveSages.cs` 先留 | MEASURED: playable.json 66711 seq 1 has 5 targets and 5 ToDos, all `qty 0`, `counterMax 0`, counters UI8AL/BH/BL/CH/CL. ClientQuests.cs:545 `Credit(..., Math.Min(st.Qty, ...))` gives need 0 → `Advance` at :419. The lanes did not flag it. The fix belongs in the shared rule, not in a quest-specific class (see owner decision 2). In range this is the only installed multi-target talk with qty 0 (MEASURED scan: 69417, 65907 and 65927 have qty = targets). |
| 10 | 65964 scene 5 proposal (msq2x-255) | 先留 (that lane's separate decision) | Codex does not cover it. |
| 11 | 2.5 / 2.55 split | Record only | MEASURED: ScenarioTree Column4 labels are T_VER210 ×10, T_VER220 ×14, T_VER230 ×14, T_VER240 ×18, T_VER250 ×24. The 2.1-2.4 boundaries equal the lanes' splits. ScenarioTree does not separate 2.5 from 2.55; only the Quest Id 5nn/6nn digit does (lane, INFERRED). |
| 12 | Other Codex arr-post folders (two-talks, three-talks, two-step-zero, 65855-objects, ultima*, waking-sands-doors, duty-867, solo-*, optional-quests) | Out of range | They concern 2.0 quests, the external start 70058, or other genres. |

Totals: 接 6 (items 1, 2, 3, 4, 5, 11), 要改 2 (msq2x-24-25 entry 65963; 66711 rule), 先留 5 (66979, 66996, 65614, FiveSages.cs, 65964 proposal); 1 out of range.

## Switches

None. The folder is inert: nothing in `src/**/*.cs` or `work/original-client-run/*.py` names `e27-arr-post` (test `Inert`). There is no quest to append, and `register.json` `quests` is `[]`.

## Patch

`0001-e27-c5-arr-post.patch` adds 4 NEW files and modifies nothing:

| File | Content |
|---|---|
| `data/original-client/quests/e27-arr-post/stations.json` | Reconciled table, 80 rows. Columns: station, questId, name (Quest sheet), nativeId, scenarioTree {order, label}, previous/join/next (Quest sheet PreviousQuest), inPlayable/playableOrder (HEAD), capabilities (definitions-e25d), codex {status, inDefaultQuestCatalog}, owner lane, laneStatus/laneDetail (exact blocker), otherLanes, decisionVsCodex. |
| `data/original-client/quests/e27-arr-post/register.json` | Owners, the superseded entry, counts, Codex decisions, notAdopted (FiveSages), merge notes, `quests: []`, `switches: []`. |
| `tools/original-client/quests/e27_arr_post/arr_post.py` | `build` writes only to `--out`. `check` is read-only and re-derives every column from the sheets and repo data. With `--lanes` it also checks the lane registers. It enforces one owner per quest, no second registering lane, the non-installed set = Codex missingFromDefault, ScenarioTree order = station order, an exact blocker for each OPEN quest, and inertness. |
| `tools/original-client/quests/e27_arr_post/test_arr_post.py` | 21 unittest cases: 6 positive and 14 negative mutations (name, previous, join, tree order, owner, missing row, inPlayable, register quests, switches, counts, decision text, two versions, OPEN without blocker, lane status), plus inertness. Env: `E27AP_REPO_ROOT`, `E27AP_DEFS`, `E27AP_LANES`, `E27AP_MERGED=1`. |

Merge for the integrator:
1. Apply the three lane merges, but drop 65963 from `e27-msq2x-24-25/register.json` `open[]` (its checker would otherwise call a registered quest OPEN once merged).
2. Rerun `arr_post.py check --repo-root . --lanes <folder with the three lane patches applied> --merged`.
3. In merged mode the HEAD-only comparisons (inPlayable, the Codex set) are skipped. Rebuild `stations.json` after the merge if a current table is wanted.

## What I ran (scratch: C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/c5ap)

1. Read the Codex arr-post README, scope.json and audit.py, the five-sages / three-talks / two-talks / two-step-zero / scene-dispatch-audit / optional-quests / 65855-objects STATUS files, and work/codex/arr-base/quest-status.json (the reasons for the 43).
2. Read the STATUS files of the three lanes. Applied their patches into `scratch/c5ap/lanes` with `git apply` and read their register.json files.
3. Compared msq-arr stations 142-221 with Codex order: equal (MEASURED).
4. Row-filtered reads of Quest and ScenarioTree through `tools/story/_msq_schema.py` (no rescan): names, Ids, PreviousQuest/Join, Column4/Column6.
5. Read playable.json 66711 seq 1 and ClientQuests.cs Talk/Credit/HandOver (lines 406-420, 535-563). Read definitions-e25d for 66979/66996/65614/65963. Checked that TradeMulti is absent from HEAD.
6. `arr_post.py build --lanes scratch/c5ap/lanes`: counts installed 37, registered 4, open 39. Then `check`: 0 errors.
7. `test_arr_post.py`: 21 OK with lanes, and 21 OK (2 skipped) without lanes. Also 21 OK on a scratch folder made by `git apply` of the final patch.
8. `git apply --check -v work/e27/lanes/c5-arr-post/0001-e27-c5-arr-post.patch` from the repo root at HEAD 58ece803: 4 files OK, exit 0. The three lane patches also still pass `--check` at this HEAD.

Not run: the game, any server or listener, work/e14/run-suites.sh, repo test suites, .NET (no rule probe was needed for a table-only patch; the 66711 rule reading is from source, MEASURED-static).

## Owner decisions (conservative default taken)

1. **65963**: register the msq2x-255 remap (default) or keep it OPEN until the YesNo No-status and the POPRANGE0/1 relocation are measured. Default = register. It is unreachable without a test grant because 65962 is OPEN.
2. **Multi-target talk with qty 0** (66711 here; 66313, 66284 and others per lane msq-b): choose one shared rule. Option A: when every ToDo of a talk step has qty 0 and each target has its own counter, require all targets. Option B: Codex's FiveSages.cs for 66711 only. Option B makes a second rule set, so it is not adopted. Default = no change until the owner picks A.
3. **The 2.5 / 2.55 label** stays INFERRED (ScenarioTree groups them together).

## Open items (top first)

1. **66711 ends seq 1 after the first sage** in HEAD rules (installed quest, station 142, the first post-2.0 quest). Shortest check: the rules probe `Accept(66711)` then `Talk(1007533)` should report seq 255 (prediction from source). In the client, after talking to 雅・修朵拉, does the journal still list the other four ToDos?
2. 65963: the live questions of lane msq2x-255 (scene 2 after accept, YesNo return status, position after scenes 4 and 8).
3. The natural walk stops at 69410 追星 (st143, event-enemies). The external start 70058 is not installed either (Codex scope `externalStart`).

## Reconciled station table (from stations.json; tree label = ScenarioTree Column4, codex = work/codex/arr-base/quest-status.json status)

| st | id | TC name | tree label | previous | HEAD | codex | owner lane | reconciled |
|---|---|---|---|---|---|---|---|---|
| 142 | 66711 | 拂曉之所在 | T_VER210_01_01 | 70058 | Y | 等實機 | msq2x-21-23 | installed |
| 143 | 69410 | 追星 | T_VER210_01_02 | 66711 | N | OPEN | msq2x-21-23 | OPEN |
| 144 | 69411 | 母與子 | T_VER210_01_03 | 69410 | Y | 等實機 | msq2x-21-23 | installed |
| 145 | 69412 | 前往喪靈鐘 | T_VER210_01_04 | 69411 | Y | 等實機 | msq2x-21-23 | installed |
| 146 | 69413 | 黑衣森林的覺醒者 | T_VER210_01_05 | 69412 | Y | 等實機 | msq2x-21-23 | installed |
| 147 | 66725 | 善王駕到 | T_VER210_01_06 | 69413 | Y | 等實機 | msq2x-21-23 | installed |
| 148 | 66726 | 大逆不道 | T_VER210_01_07 | 66725 | N | OPEN | msq2x-21-23 | OPEN |
| 149 | 66727 | 邪惡的引路人 | T_VER210_01_08 | 66726 | Y | 等實機 | msq2x-21-23 | installed |
| 150 | 66728 | 白與黑 | T_VER210_01_09 | 66727 | N | OPEN | msq2x-21-23 | OPEN |
| 151 | 69414 | 前往石之家 | T_VER210_01_10 | 66728 | Y | 等實機 | msq2x-21-23 | installed |
| 152 | 69415 | 拂曉的使命 | T_VER220_01_01 | 69414 | N | 等實機 | msq2x-21-23 | REGISTERED |
| 153 | 66882 | 水晶失竊事件 | T_VER220_01_02 | 69415 | N | OPEN | msq2x-21-23 | OPEN |
| 154 | 66883 | 異邦的來訪者 | T_VER220_01_03 | 66882 | N | OPEN | msq2x-21-23 | OPEN |
| 155 | 69416 | 安身之處 | T_VER220_01_04 | 66883 | Y | 等實機 | msq2x-21-23 | installed |
| 156 | 69417 | 多瑪的孩子們 | T_VER220_01_05 | 69416 | Y | 等實機 | msq2x-21-23 | installed |
| 157 | 66888 | 前往烏爾達哈 | T_VER220_01_06 | 69417 | N | OPEN | msq2x-21-23 | OPEN |
| 158 | 69418 | 新的開拓者 | T_VER220_01_07 | 66888 | Y | 等實機 | msq2x-21-23 | installed |
| 159 | 66892 | 兩位領袖 | T_VER220_01_08 | 69418 | Y | 等實機 | msq2x-21-23 | installed |
| 160 | 66894 | 逝於海中的生命 | T_VER220_01_09 | 66892 | N | OPEN | msq2x-21-23 | OPEN |
| 161 | 66895 | 超越之力與不滅之人 | T_VER220_01_10 | 66894 | N | OPEN | msq2x-21-23 | OPEN |
| 162 | 66896 | 利維坦討伐戰 | T_VER220_01_11 | 66895 | Y | 等實機 | msq2x-21-23 | installed |
| 163 | 66897 | 決戰利姆薩・羅敏薩 | T_VER220_01_12 | 66896 | N | OPEN | msq2x-21-23 | OPEN |
| 164 | 66898 | 海都的地下組織 | T_VER220_01_13 | 66897 | Y | 等實機 | msq2x-21-23 | installed |
| 165 | 66899 | 混沌的漩渦 | T_VER220_01_14 | 66898 | Y | 等實機 | msq2x-21-23 | installed |
| 166 | 66978 | 暴雨將至 | T_VER230_01_01 | 66899 | Y | 等實機 | msq2x-21-23 | installed |
| 167 | 66979 | 追查難民暴動的原因 | T_VER230_01_02 | 66978 | N | 等實機 | msq2x-21-23 | OPEN |
| 168 | 69419 | 手握武器的人們 | T_VER230_01_03 | 66979 | N | OPEN | msq2x-21-23 | OPEN |
| 169 | 69420 | 黑手的下場 | T_VER230_01_04 | 69419 | Y | 等實機 | msq2x-21-23 | installed |
| 170 | 66982 | 前線計畫 | T_VER230_01_05 | 69420 | Y | 等實機 | msq2x-21-23 | installed |
| 171 | 66983 | 無盡的紛爭 | T_VER230_01_06 | 66982 | Y | 等實機 | msq2x-21-23 | installed |
| 172 | 66984 | 雷神拉姆 | T_VER230_01_07 | 66983 | Y | 等實機 | msq2x-21-23 | installed |
| 173 | 69421 | 制裁之雷 | T_VER230_01_08 | 66984 | N | OPEN | msq2x-21-23 | OPEN |
| 174 | 66989 | 神靈歸位、靈魂輪迴 | T_VER230_01_09 | 69421 | Y | 等實機 | msq2x-21-23 | installed |
| 175 | 66992 | 絕不倒下 | T_VER230_01_10 | 66989 | N | OPEN | msq2x-21-23 | OPEN |
| 176 | 66993 | 先鋒組織 | T_VER230_01_11 | 66992 | N | 等實機 | msq2x-21-23 | REGISTERED |
| 177 | 66994 | 喧囂的街角 | T_VER230_01_12 | 66993 | Y | 等實機 | msq2x-21-23 | installed |
| 178 | 66995 | 風霜驟臨 | T_VER230_01_13 | 66994 | N | OPEN | msq2x-21-23 | OPEN |
| 179 | 66996 | 艾奧傑亞的守護者 | T_VER230_01_14 | 66995 | N | 等實機 | msq2x-21-23 | OPEN |
| 180 | 65588 | 抄寫師的陰影 | T_VER240_01_01 | 66996 | N | OPEN | msq2x-24-25 | REGISTERED |
| 181 | 65589 | 第四分隊的危機 | T_VER240_01_02 | 65588 | N | OPEN | msq2x-24-25 | OPEN |
| 182 | 65590 | 來自皇都的特使 | T_VER240_01_03 | 65589 | Y | 等實機 | msq2x-24-25 | installed |
| 183 | 65593 | 生還者的證言 | T_VER240_01_04 | 65590 | Y | 等實機 | msq2x-24-25 | installed |
| 184 | 65598 | 嚴寒中的合作 | T_VER240_01_05 | 65593 | Y | 等實機 | msq2x-24-25 | installed |
| 185 | 65605 | 追蹤內鬼 | T_VER240_01_06 | 65598 | N | OPEN | msq2x-24-25 | OPEN |
| 186 | 65610 | 剿滅特別行動隊 | T_VER240_01_07 | 65605 | N | OPEN | msq2x-24-25 | OPEN |
| 187 | 65611 | 別有洞天 | T_VER240_01_08 | 65610 | N | OPEN | msq2x-24-25 | OPEN |
| 188 | 65613 | 雪原追擊 | T_VER240_01_09 | 65611 | N | OPEN | msq2x-24-25 | OPEN |
| 189 | 65614 | 交織的陰謀 | T_VER240_01_10 | 65613 | N | 等實機 | msq2x-24-25 | OPEN |
| 190 | 69422 | 隱蹤匿跡 | T_VER240_01_11 | 65614 | Y | 等實機 | msq2x-24-25 | installed |
| 191 | 69423 | 抄寫師捕捉作戰 | T_VER240_01_12 | 69422 | Y | 等實機 | msq2x-24-25 | installed |
| 192 | 65618 | 賢人穆恩布瑞達 | T_VER240_01_13 | 69423 | N | OPEN | msq2x-24-25 | OPEN |
| 193 | 65620 | 冷若霜雪的冰神濕婆 | T_VER240_01_14 | 65618 | N | OPEN | msq2x-24-25 | OPEN |
| 194 | 65622 | 銀白的女神殿騎士 | T_VER240_01_15 | 65620 | Y | 等實機 | msq2x-24-25 | installed |
| 195 | 65623 | 雲開霧散 | T_VER240_01_16 | 65622 | Y | 等實機 | msq2x-24-25 | installed |
| 196 | 65624 | 大鬥將的末路 | T_VER240_01_17 | 65623 | N | OPEN | msq2x-24-25 | OPEN |
| 197 | 65625 | 寒冰的幻想 | T_VER240_01_18 | 65624 | Y | 等實機 | msq2x-24-25 | installed |
| 198 | 65899 | 艾奧傑亞的支柱 | T_VER250_01_01 | 65625 | N | OPEN | msq2x-24-25 | OPEN |
| 199 | 65900 | 黑市交易 | T_VER250_01_02 | 65899 | N | OPEN | msq2x-24-25 | OPEN |
| 200 | 65901 | 收繳來的武器 | T_VER250_01_03 | 65900 | N | OPEN | msq2x-24-25 | OPEN |
| 201 | 65902 | 前往密約之塔 | T_VER250_01_04 | 65901 | N | OPEN | msq2x-24-25 | OPEN |
| 202 | 69424 | 穆恩布瑞達的秘策 | T_VER250_01_05 | 65902 | Y | 等實機 | msq2x-24-25 | installed |
| 203 | 65904 | 帝國軍迎擊作戰 | T_VER250_01_06 | 69424 | N | OPEN | msq2x-24-25 | OPEN |
| 204 | 65905 | 迎戰尊嚴王 | T_VER250_01_07 | 65904 | N | OPEN | msq2x-24-25 | OPEN |
| 205 | 65965 | 犧牲與誓言 | T_VER250_01_08 | 65905 | N | OPEN | msq2x-24-25 | OPEN |
| 206 | 65906 | 伊達的決心 | T_VER250_01_09 | 65965 | Y | 等實機 | msq2x-255 | installed |
| 207 | 65907 | 來自伊修加爾德的請求 | T_VER250_01_10 | 65906 | Y | 等實機 | msq2x-255 | installed |
| 208 | 65908 | 邪龍狂嘯 | T_VER250_01_11 | 65907 | Y | 等實機 | msq2x-255 | installed |
| 209 | 65909 | 投身戰場 | T_VER250_01_12 | 65908 | Y | 等實機 | msq2x-255 | installed |
| 210 | 65927 | 召集義勇兵 | T_VER250_01_13 | 65909 | Y | 等實機 | msq2x-255 | installed |
| 211 | 65954 | 交錯的思緒 | T_VER250_01_14 | 65927 | N | OPEN | msq2x-255 | OPEN |
| 212 | 70127 | 皇都伊修加爾德保衛戰 | T_VER250_01_15 | 65954 | N | OPEN | msq2x-255 | OPEN |
| 213 | 65956 | 塔塔露的憂鬱 | T_VER250_01_16 | 70127 | N | OPEN | msq2x-255 | OPEN |
| 214 | 65957 | 進擊的塔塔露 | T_VER250_01_17 | 65956 | N | OPEN | msq2x-255 | OPEN |
| 215 | 65958 | 大家都愛塔塔露 | T_VER250_01_18 | 65957 | N | OPEN | msq2x-255 | OPEN |
| 216 | 65959 | 臨時護衛 | T_VER250_01_19 | 65956 | N | OPEN | msq2x-255 | OPEN |
| 217 | 65960 | 乙太學者的再次調查 | T_VER250_01_20 | 65959 | N | OPEN | msq2x-255 | OPEN |
| 218 | 65961 | 慶功會為誰而開 | T_VER250_01_21 | 65958,65960 | Y | 等實機 | msq2x-255 | installed |
| 219 | 65962 | 廢棄月臺的偶遇 | T_VER250_01_22 | 65961 | N | OPEN | msq2x-255 | OPEN |
| 220 | 65963 | 漫長的慶功會 | T_VER250_01_23 | 65962 | N | 等實機 | msq2x-255 | REGISTERED (255 over 24-25) |
| 221 | 65964 | 希望的燈火 | T_VER250_01_24 | 65963 | Y | 等實機 | msq2x-255 | installed |

## 2026-12-12 FINAL pass (HEAD f61df076)
- **REVIEW nit 1 fixed.** The checker no longer needs the untracked `state/test-work/story-schemas/04c6….Quest.yml`. When that file is absent, it uses the tracked, byte-identical `work/lane-leves/schemas/Quest.yml`, and both are pinned to SHA-256 014d8b64…d6ce. A test was added.
- **REVIEW nit 2 fixed.** Added `--exd` (or env `E27AP_EXD`).
- **Regenerated at HEAD f61df076.** Rebuilt in a clean `git archive` copy with no `state/`:
  - counts 37 / 4 / 39;
  - `stations.json` and `register.json` byte-identical to the shipped files;
  - `check` 0 errors, with and without `--lanes`, and with `--merged`;
  - unittest 22/22 (2 skipped without lanes).
- **Merge step and line endings.** The 65963 drop no longer fails the shipped table, because the superseded listing is ignored in `otherLanes`. The schema hash is taken after CRLF→LF.
- **Tests.** Now 23. Results: check 0 errors and unittest OK, both before and after the drop, merged and unmerged, and on a CRLF clean clone.
- **Final patch.** `FINAL/0001-e27-c5-arr-post.patch`.
