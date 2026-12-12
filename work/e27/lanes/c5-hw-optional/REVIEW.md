# Review c5-hw-optional (read-only; no suites run)
Verdict: integrate-after-fix (one small item).
- git apply --check: exit 0 at 883b2545. 149 new files, all under data/original-client/quests/e27-hw-optional/.
- Inert: register[] empty, enabled=false, nothing under src/ or tools/ mentions the folder. No network code; subprocess only runs the local builder in tests. The one absolute-path string is a test mutation.
- Names: 14 quest names (67817, 69539, 67745, 67652, 69496, 69494, 67738, 67764, 67822, 67931, 67646, 67644, 67870, 67869) and genre names found verbatim in data/story/quests (TC-derived). NPC 弗朗塞爾 (1033987) matches. Raw sheets not re-read; the checker does that.
- No invented enemy names (bnpcNameId null), no multi-human features. STATUS.md is honest: it lists what was not run and which labels are INFERRED or OPEN.
- Fix: 67645, 67646, 67659 mirror quests already defined by Codex job-quests. Drop those 3 files from the patch, or have job-quests win, to avoid a second definition.
