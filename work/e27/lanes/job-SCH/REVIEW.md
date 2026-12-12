# Review job-SCH (read-only)

Verdict: integrate

- Patch: git apply --check rc 0; 16 new files only (12 quest wrappers, inventory.json, register.json, 2 tools under tools/e27/job_sch). No existing file touched.
- Inert: every wrapper has enabled/registered/live false; register.json register is empty; nothing loads e27-job-SCH/. The checker asserts the register stays empty (it must be updated deliberately when a quest becomes registerable).
- Hygiene: grep of the patch finds no absolute user paths, no network or subprocess code (root and out dir passed as arguments).
- Names: 17 names spot-checked against data/original-client/quests/class-ACN-SMN-SCH.json (the 8 SCH quests, 固執的夾擊戰術, 灑脫的佯攻戰術, 巴術最高級命題的證明, 青葉的思考, 學者之證, 鼓舞激勵之策, 士氣高揚之策, 阿爾卡・佐爾卡): all present verbatim. The remaining actions (生命活性法, 野戰治療陣, 中毀滅) are asserted by the checker against the class file reward ids.
- Values: definitions are verbatim copies of definitions-e25d.json (checker compares equality); previous quests, reward actions and coverage status are re-derived from the class and coverage files; unknowns (65997 reward 217, QB enemy names, SCH action unlock wiring) are recorded as OPEN rather than invented.
- Checker has real assertions (about 15 chk() families with FAIL output). STATUS.md is honest: only the builder, the checker on a scratch overlay and git apply --check ran; no client or server.
- Caveat: I could not re-run the checker (python is unavailable in this shell, exit 49). The result is taken from STATUS.md.
- Optional follow-up, not blocking: the checker is bound to the exact FrontServedCapabilities snapshot in ClientQuests.cs, and ClientQuests.cs is currently modified in the working tree. Rerun the checker after merge.
