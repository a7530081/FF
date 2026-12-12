# class-ACN FINAL (巴術士 Lv5-30 class quests)

Verdict: **ready-data-only** (inert evidence register + checker; 0 quests become playable)

Codex version: none exists (work/codex/takeover2/class-ACN absent). Codex's earlier starter/advance ACN rows were compared by the lane checker: 1 correction kept (65991 seq3 event enemies = Level rows 4260926 AND 4260927, count 2; 65996 seq6 likewise).

Review (REVIEW.md was missing; done here): patch = 5 NEW files only, no existing file edited, no hooks, no switch; nothing loads register.json; no sockets/subprocess in tools; sheet-derived names verbatim. Independent spot-check against installed TC sheets (Quest, ENpcResident): 7 quest names + 14 NPC names (圖比爾蓋姆 1000909, 克・莉霞 1005199/1005208, 多多贊恩 1003505, 目擊者 1005227, 里爾吉恩 1005251 ...) all equal. Nothing invented; blockers are stated as MEASURED/INFERRED/OPEN in STATUS.md. Tests assert real things (13 cases incl. negative: registering a blocked or already-playable quest is an issue; Codex diff asserted).

Patch: FINAL/class-ACN.patch (sha256 50a8e0d73f0a4db4d7c55011ae84f4c44c2fbc7a29edb7c13a1970fd8caeddfc), unchanged from the lane's patch; re-verified against current HEAD f61df076.
Files added: data/original-client/quests/e27-class-ACN/register.json; tools/e27-class-acn/{_common,build_register,check_class_acn,test_check_class_acn}.py
Hooks: none. Switch: none.

Playable after integration: **0**. Quests 65991, 65992/65993 (Lv10 pair), 65994, 65995, 65996, 65997 stay blocked; 66639 黃玉的魔紋 is already in playable.json and unreachable only via 65992/65993.
Capabilities each needs (live/implementation work): 65991 eobj-interact + event-enemies; 65992/93 quest-battle (QB 50); 65994 eobj-interact + event-enemies + quest-battle (QB 51); 65995 eobj-interact (wait-at-location) + quest-battle (QB 52); 65996 emote + eobj-interact + event-enemies (+ hand-over); 65997 quest-battle (QB 53) (+ hand-over). Open live questions 1-4 in STATUS.md.

Checks run (scratch, E27_ACN_ROOT = main tree read-only): `git apply --check` from repo root OK; real apply into empty scratch OK; check_class_acn.py `issues=0 notes=19 sheetChecked=True`, Codex diffs 1 (expected); test_check_class_acn.py 13/13 OK.

Conflicts with other lanes: no file or id-path collision (this lane owns data/original-client/quests/e27-class-ACN/). The same quest ids are held (closed) in other lanes' own folders: gap-data-1 (65994), gap-data-3 (65991-65994), gap-order-1 (65993), gap-data-5 (65992, which cites this lane as source). All are inert held records; integrator must register each quest id from only one lane, and only after its capability exists.
