# wire-gold-saucer READY (2026-12-12, checked at HEAD 54c880c4)

**Verdict: ready** (default-off wiring; engineering checks only, nothing sent to or seen in the client).

**Codex version:** none. There is no work/codex/takeover2/wire-gold-saucer, and no Codex STATUS table row names this lane. Our version is used unchanged.

## Patch
`FINAL/wire-gold-saucer-FINAL.patch` (regenerated in scratch from the applied files, LF). Its content is identical to `../wire-gold-saucer.patch`; only the `index` lines differ. REVIEW.md therefore still applies. `git apply --check` from the repo root passes at 54c880c4. sha256 starts with 33a45c0c6a2fc2bf.

Files it adds (new files only, nothing existing edited):
- src/Reimagined.OriginalFront/E27/GoldSaucerHost.cs
- work/original-client-run/e27_gold_saucer_front.py
- work/original-client-run/e27_gold_saucer_replay.json
- work/original-client-run/e27_gold_saucer_test.py

## Hooks the integrator adds
These are listed in `FINAL/HOOKS.md` and in the table in `FINAL/apply_final_hooks.py`, which asserts each anchor is unique.
- Program.cs: 3 lines. The field goes after `private RoomWarpHost? roomWarps;`. The `saucer-op` case goes before `case RoomWarpHost.MessageType ...`. `GoldSaucerChecks.Run` goes after `TrialMoveChecks.Run(a, dir, Check);`.
- bridge_front.py: 3 hooks. The import block goes after `    rwp = None`. The talk tap goes after `rwp.on_client(self, op, p)`. The `saucer-result` line goes after the `RULES %s` return in `on_rules`.
- run-suites.sh: add `OF_SAUCER` to an `unset` line. Optionally add `[ -f e27_gold_saucer_test.py ] && pyone e27_gold_saucer_test.py`.

## Switch
`OF_SAUCER=1`, read by both the host and the front. It is off when unset. The name is shared with sys-gold-saucer, whose Python library has no caller.

## What becomes playable after integration: 0
Nothing becomes playable. With the switch on, the client still gets exactly today's EventStart 721 + EventFinish 177 answer. A Triple Triad talk only adds a log line and a rules message, and no MGP is credited or displayed. The 35 TripleTriad NPC links are recognised; they do not count as playable content. Each item below still needs a capability or a live measurement:
- **Triple Triad match:** the window wire (open, deck, place, result) is not documented in docs/original-client-*-packets.md. It needs a live capture.
- **MGP:** the currency slot for item 29 「金碟幣」, the 835 vs 298 choice and the log row are all unknown. It needs a live observation of an MGP change.
- **NPC decks and rules:** 30 TripleTriad columns are undecoded.
- **金碟遊樂園 (territory 144):** there is no data/original-client/npcs/144.json.
- **Cactpot, GATEs, racing, arcade, fashion report, mahjong:** no wire for any of them.

## Checks run (scratch copy of HEAD outside the repo; the main tree is untouched)
- `git apply` into a fresh tree, both alone and together with the other three wire lanes, then the hooks: anchors unique, applied OK.
- `dotnet build Reimagined.OriginalFront` with a private artifacts path: lane alone 0 warnings / 0 errors; all four lanes plus hooks 0 / 0.
- Scratch harness referencing the hooked OriginalFront: `GoldSaucerChecks.Run` gives 12/12, and `OF_SAUCER` is unset again afterwards.
- `e27_gold_saucer_test.py` (venv -I -B -X utf8), lane tree and combined tree: PASS 28/28. This includes sheet rechecks: TripleTriad 142 rows from 0x230000 to 0x23008d, Item 29 「金碟幣」, and 35 NPC links.
- Name spot-check, read independently through tools/job_audit/local_excel.py: ENpcResident 1001353 「莫莫蒂」, Item 29 「金碟幣」 and PlaceName 1484 「金碟遊樂園」 all match.
- Existing front tests, 54 `test_*.py`: 33 pass in both the unhooked tree and the all-four hooked tree, with the same return code for every file. The other 21 fail identically in both trees for environment reasons (no `state/`, which may not be copied, plus missing helper modules).
- Not run: the full Bridge `--self-test`. Bridge.Load needs `territory 140` from `state/`, which may not be copied. Also not run: run-suites.sh, the client and any server.

## Review nits (not applied, left for the owner)
- `GoldSaucerHost.Disabled` / `saucer-disabled` is reached only by the self-test. With the switch off, H2 does not match and nothing is answered. The refusal list in STATUS overstates that path.
- `decode_talk` accepts 12 bytes or more. Only target and handler are read.
- Pre-existing issue outside the lane: `event_packets.handler_kind(0x23xxxx)` returns 'type0x23', so the 'TripleTriad' entry of event_flow.SCENE_UNSAFE_KINDS never matches. This is for the event_flow owner.

## Conflicts with other lanes
- No other lane's register.json, patch or HOOKS.md defines `saucer-op`/`saucer-result`, handler type 0x23 or the new file paths (grep over work/e27/lanes, FINAL folders included).
- sys-gold-saucer shares the `OF_SAUCER` name. Its proposal mentions `GoldSaucerHost` only in documents; there is no code collision.
- Shared anchors: `roomWarps` field (wire-housing), `rwp = None` (wire-repair-materia), `rwp.on_client` (wire-housing) and `TrialMoveChecks.Run` (wire-mounts-minions, wire-repair-materia). All of these were applied together in one tree and built 0/0, so they compose in any order.
