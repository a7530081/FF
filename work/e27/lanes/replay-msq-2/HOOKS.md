# replay-msq-2: hooks (all optional; the patch is inert without them, nothing reads tests/fixtures/e28-replay/)

H1 (suite, one line, in the file that runs the python checks, e.g. work/e14/run-suites.sh next to the other python lines; owner of that file):
`$PY -I -B -X utf8 tools/e28_replay/check_msq2.py --root . --rebuild --overlay data/original-client/quests/e27-b --overlay data/original-client/quests/e27-blk-msq-missing`
(drop the two --overlay arguments, and expect the 3 overlay-derived quests to be skipped by --rebuild, if those lanes are not merged; without --rebuild the check needs no overlay).

H2 (walker): a walker reads `tests/fixtures/e28-replay/msq-2/index.json` and then `<questId>.json`; keys are listed in `FORMAT.md` in that folder. No code change in existing files is needed.

H3 (after msq-b / blk-msq-missing are merged): regenerate so definitionSource points at the merged files:
`$PY -I -B -X utf8 tools/e28_replay/build_msq2.py --root . --out tests/fixtures/e28-replay/msq-2 --overlay data/original-client/quests/e27-b --overlay data/original-client/quests/e27-blk-msq-missing`
