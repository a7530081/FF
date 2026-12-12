# Review: c5-sys-leves
Verdict: integrate.

Checked by a read-only review on 2026-12-12. No suites, game, servers or git writes were run.
- `git apply --check` passes on current HEAD 6834b1cc. STATUS.md cites f353b0fe, but the patch still applies. The patch adds 7 new files and changes no existing file. All of them sit in lane-specific locations: `data/original-client/e27-sys-leves/`, `src/Reimagined.OriginalFront/E27/LeveJournal.cs` (new E27 dir, same convention as wire-crafting) and `work/original-client-run/e27_leves_{talk,replay}.py`.
- The lane is inert. register.json has `enabled:false`, `capabilities:[]` and switch `OF_E27_LEVES`, and only the literal "1" turns it on. Nothing calls LeveJournal.cs. The front hooks are in HOOKS.md and are not in the patch. Each of the two anchors occurs exactly once in both HEAD and the working-tree event_flow.py (grep -c = 1). The talk note is wrapped in try/except so it never raises. The replay checks that the packets are identical with the switch on and off.
- No private data and no network or process code. The only absolute path is the default TC exd path, which can be overridden with `TC_EXD`; it is the project's read-only install path and many tools use it. The replay states "No socket", and grep finds no socket, subprocess or connect calls.
- Spot-check against the installed TC sheets, with my own script using tools/story/_msq_schema.py: 88 comparisons, 0 mismatches.
  - Sheet battle-leve count: 191, the same as the JSON.
  - 14 random Leve rows (name, ClassJobLevel, AllowanceCost, Gil, Exp, Category) all match verbatim, e.g. 607 懷柔任務：調查羚羊的生態, 645 迎擊任務：惡神之眼巴羅爾, 611 追擊任務：骸旅團的殘黨部隊.
  - All 20 levemete ENpcResident names match, e.g. 1000105 蒂爾尼 and 1000821 奇娜・莉艾佳.
  - All 17 text rows (HowToPage, Addon, LogMessage) match.
  - GuildleveAssignment: Quest[1]=65536 is dropped from gateQuests on 12 rows. This is the documented OPEN placeholder and was not invented.
- One rule set. The C# LeveJournal replaces Codex leves.py, and Codex leves.patch is explicitly kept out. The unlock and levemete tables stay in open-levequest, which already has an integrate verdict. No multi-human features.
- The checkers make real assertions: the register is inert, the sheet values are re-read, and SelfCheck replays cap 16, the retry/finish sequence, allowance cost and the abandon/running refusals. STATUS.md is honest: it labels MEASURED, INFERRED and OPEN separately and claims no client behaviour.

Integrator notes, not blockers:
- Apply the HOOKS.md F1/F2 lines.
- Add `OF_E27_LEVES` to the unset lines in work/e14/run-suites.sh.
- Refresh the HEAD hash in STATUS.md.
