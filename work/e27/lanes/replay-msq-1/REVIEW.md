# REVIEW replay-msq-1 (2026-12-13, read-only)

Verdict: integrate.

- `git apply --check` passes. 77 files, all new: 72 fixtures, index.json, FORMAT.md, 3 tools under tools/e28_replay/.
- Applied to a scratch repo, the 7 unit tests pass with `E28_DATA_ROOT=D:/Download/remake`. Without that variable the tests fail on a missing data path, because the root defaults to the scratch repo. The tests are mutation-style and assert real values. The checker does not run here because its subprocess call is in the unrun `--rebuild` path.
- Inert and default-off: nothing existing is edited or referenced. No absolute user paths appear in the patch (grep of fixtures and tools). Network: the only `http` matches in the patch text are inside quest data, and there are no socket, urllib or requests imports. The only `subprocess` use runs the local build script for `--rebuild`.
- Names: I spot-checked 10 NPC names from the fixtures against `data/original-client/quests/definitions-e25d.json`. All 10 occur there (希希多亞, 茨布・卡瑪佐姆, 繆恩, 努努佐夫, 梅爾維布, 茲茲梅達, 瓦林, 阿特比爾姆, 利斯弗洛, 佛茹阿爾). I did not check them against the raw TC sheet.
- Labels: STATUS separates MEASURED, INFERRED and OPEN honestly. Nothing is invented: the one unnamed event enemy in 66039 is left null, and 7 steps with no completing action are listed as gaps.
- Notes, not blockers: rebuild with `--overlay` once the gap-data and gap-order lanes merge. The 8 quests whose overlays differ from e25d should be re-checked at that point.
