# REVIEW class-THM (done during FINAL, 2026-12-12; the lane had no REVIEW.md before)

Verdict: ready-data-only (inert). See FINAL/READY.md.

- `git apply --check` at HEAD f61df076: OK. 3 new files, no existing file touched; no network/process code; the only absolute path is the project-level read-only TC install default (now overridable with E27_TABLES).
- Names/ids spot-checked against the installed TC sheets (20 entries, all equal to register.json): ENpcResident 1002027 法法弗諾, 1002279 雅雅凱, 1001709 可可比格, 1001708 可可布奇, 1002300 生氣的商人, 1002301 憤怒的商人, 1002302 情緒激動的商人, 1002322 咒術士的屍體, 1002307 可疑的妖異學者, 1004070 蓋布哈德; BNpcName 289 水蜥, 1177 蜥蜴人破壞者, 1213 茉門的傳教魔, 1216 盤旋兀鷲; Emote 10 哭泣; the seven quest names vs data/story/quests/<id>.json.
- Nothing invented: event enemies without a BNpcName are reported as `kill-no-bnpcname`; the 1177 candidate is labelled INFERRED (also found independently by gap-data-6 and gap-data-1).
- Tests assert real things: blocker derivation per kind, spawn source resolution, stale-register detection (tampered blockers/kills/status), ids and levels, sheet equality.
- Fix applied: LF endings; E27_TABLES override.
