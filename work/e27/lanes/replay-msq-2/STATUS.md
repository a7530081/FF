# replay-msq-2 STATUS (2026-12-12)

Engineering data only. Nothing was played, no client, game, server or listener was started; main tree untouched except this folder.

Deliverable: `replay-msq-2.patch` (= FINAL/replay-msq-2.patch, 78 new files, `git apply --check` from the repo root: OK; sha256 prefix 94b688f2f758cb5e). `stage/` mirrors the files; `make_patch.py` builds the patch from `stage/`.

## Selection
`data/original-client/catalogue/msq.json`: 218 quests have patch "2.0". First third = 218//3 = 72, middle = next 73 = catalogue orders 73-145 (66082 森都與沙都 ... 66347 憤怒的風車看守人, incl. 69392-69400). MEASURED catalogue msq.json.

## Files (all new)
- `tests/fixtures/e28-replay/msq-2/<id>.json` x73, `index.json`, `FORMAT.md` (the format; tool-walker had no folder, so the format follows replay-real-host's quest/NPC/scene/seq vocabulary).
- `tools/e28_replay/build_msq2.py` (builder), `check_msq2.py` (checker, optional --rebuild byte compare), `test_check_msq2.py` (7 tests).

## Sources of each fixture
- 70 quests: `data/original-client/quests/definitions-e25d.json` (decoded script + client sheets; playable.json lists 34 of the 73).
- 66284 橋上的證言: msq-b overlay (corrected seq-1 scene mapping, label speaker-pair, INFERRED).
- 66280 蠻神拉姆, 66282 從森林歸來: blk-msq-missing overlay (they have no definition in e25d; scene bindings INFERRED, their `e27.open` items are copied into `open`).
- Overlays were taken from the lanes' patch files / stage into a scratch dir outside the repo; the builder reads them with `--overlay`.

## Content (computed from the fixtures)
73 quests, 283 steps, 580 actions: talk 320, interact-eobj 89, talk-issuer 73, handover 32, kill 26, enter-area 15, duty 8, quest-battle 8, emote 5, range-listener 3, enter-territory 1.
Labels: NPC/EObj ids, names, positions, items, BNpcName ids and emote ids are copied from the definitions (sheet-derived, MEASURED sheet rows as recorded there by the definition's `evidence`). Scene bindings: 158 actions MEASURED-script (confidence `structure`), 365 INFERRED (order-exact, order-dp, join, speaker-pair, e27-inferred). Duty and quest-battle pairing to a step is INFERRED where a `label` says so (quest battle `placementCandidate afterSeq`, instance row by step type).
Live: only 69393 輕快的問候 was exercised in the client (work/e28/live3.md addendum, MEASURED-live: emote 11 credited, report at 伊達 not offered, cause OPEN); recorded in its `liveEvidence`. Everything else: not played.
OPEN: 28 fixtures carry `open[]` (order-dp scene bindings, event enemies with a talk target "K2", no scene mapping for a step, missing duty/battle id). 66196 seq 4 has no completing action (definition gate "no scene mapping"); the checker prints it as a warning.

## What I ran
- builder: `build_msq2.py --root <repo> --out stage/tests/fixtures/e28-replay/msq-2 --overlay <scratch ov-b> --overlay <scratch ov-m>`: wrote 73.
- `check_msq2.py --rebuild` with the same overlays: PASS, 0 errors, 1 warning (66196 seq 4). Checks: selection equals the catalogue; name/level/order/previous quests/issuer/receiver equal the catalogue; accept(0)..report(255) with seqAfter chain; action numbering; ops known; talk has npcId; handover has items; kill has BNpcName id and name; emote has id and target; `path` references resolve.
- `test_check_msq2.py` (E28_DATA_ROOT=<repo> E28_FX_ROOT=stage): 7 tests OK (positive, 5 negative mutations, inertness: no src/ or work/original-client-run code names the folder).
- `git apply --check` OK. Not run: any suite runner, game, listener, .NET.

## Known limits
- Kill names are the definitions' BNpcName strings; this lane did not rerun tools/job_audit/check_enemy_names.py. 
- The checker compares against the catalogue and the definitions it was built from; it does not re-read the TC sheets, so it is a consistency check, not a new source check.
- Walker semantics of "all-of" for multi-target steps are a conservative choice (ToDo lists each target); 66207/69393 live notes show the per-NPC flag layout is still wrong in the front.
