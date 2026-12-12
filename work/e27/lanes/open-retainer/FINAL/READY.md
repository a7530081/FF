# READY: open-retainer (2026-12-12, HEAD cd242cec)

**Verdict: ready-data-only** (9 inert new files; no hook; nothing playable).

**Codex version: none.** No `work/codex/takeover2/open-retainer`. No REVIEW.md existed; review done here.

## One fix applied (only change vs our original patch)
The original patch added a trailing space on one line of `tools/original-client/e27-open-retainer/build_retainer_data.py` (line 160), so `git apply` warned "trailing whitespace". Removed in `open-retainer-final.patch` (a pure whitespace edit of that one `+` line; hunk sizes unchanged). `--whitespace=error-all` now passes. Generated JSON is unaffected.

## Files in FINAL
`open-retainer-final.patch` (`git apply --check` OK at HEAD cd242cec), `register.json` (the one the patch adds), `READY.md`.

## Files the patch adds (9, new only)
`data/original-client/e27-open-retainer/`: `register.json`, `retainer-unlock-quests.json`, `retainer-desks.json`, `retainer-items.json`, `retainer-venture-sheets.json`, `retainer-script-calls.json`, `retainer-gaps.json`; `tools/original-client/e27-open-retainer/`: `build_retainer_data.py`, `check_retainer_data.py`.

## Review done here
- New files only, LF; inert (nothing in src/ reads them; register `waitsForFront`, "do not add to playable.json"); no network/process code.
- Names verbatim: all 11 `retainer-items.json` item names equal the Item sheet (7064 傳喚鈴, 21072 探險幣, 8837 僱員營業證書, ... 41783 出眾僱員冒險錄). Quest/NPC/enemy names are rebuilt from local data by the builder and compared by the checker ("committed == rebuilt").
- Checker: `open-retainer check [structural+sources]: 71 checks, 0 failed` run on the scratch apply of the FINAL patch with `--repo` = main repo (needs data/story and D:/Download/nj4h96/tables; the sources stage is skipped silently if either is missing, so run it where both exist).
- Open items stay OPEN: hiring gate (Lv17 vs after 66045 拂曉血盟), RetainerTask* column meaning, RetainerInformation 693 layout, 179 = ScreenImage id (INFERRED).

## Hooks / switch
None; no switch. Integrator adds nothing; do not add 66968/66969/66970 to playable.json.

## Playable after integration: 0
Would become playable only with: event-npc, event-enemies (OF_QUEST_EVENT_ENEMIES trial exists), eobj-interact, cutscene, unlock-screen-image (register `waitsForFront`) for 66968 僱員大探險（格里達尼亞）, 66969（利姆薩・羅敏薩）, 66970（烏爾達哈）; then CustomTalk 720905 desk flow (event_flow.py treats CustomTalk as scene-unsafe), retainer roster store, retainer maker packets, RetainerInformation 693 payload (lobby currently sends 0 retainers), bell 7064 use, venture timers/results. Each needs live capture.

## Checks run
`git apply --check`; scratch apply with `--whitespace=error-all`; check_retainer_data.py 71/0 failed; 11 item names. Not run: .NET (no code), game, server, live client.

## Conflicts with other lanes
No path or id collision. `c5-sys-retainers` (FINAL ready-data-only, paths e27-sys-retainers, e27_retainers_*) explicitly defers to this lane for unlock quests 66968/66969/66970, desks and items and only adds the venture catalogue/rules; complementary, integrate both.
