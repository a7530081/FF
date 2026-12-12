# READY: c5-sys-emotes (2026-12-12)

**Verdict: ready-data-only** (emote catalogue + default-off gate; the only hook is an optional diagnostic log line).

**Version chosen:** ours. No work/codex/takeover2 version exists. Codex `solo-round2/emotes/rules.patch` (Emotes.perform credit, once-per-target) is not adopted: it duplicates the live path OF_QUEST_EMOTE -> QuestHost.OnEmote -> RunService.QuestEmote -> QuestRules.Emote (ClientQuests.cs), whose distinct-NPC rule already covers it.

## Files in FINAL
- `c5-sys-emotes-0001.patch` (regenerated against HEAD f61df076, 5 new files, `git apply --check` OK), `HOOKS.md` (anchor re-verified: bridge_front.py:2070 occurs once).
- Change vs the lane's first patch (REVIEW nit fixed): `e27_emotes_test.py` no longer probes a hard-coded D:/ fallback path; it tries `derive()` and prints SKIP on ImportError/OSError, and skips the quest cross-check when definitions-e25d.json is absent. Line endings kept CRLF.

## Files the patch adds
- `data/original-client/e27-sys-emotes/emotes.json` (278 named emotes), `data/original-client/e27-sys-emotes/register.json`
- `work/original-client-run/e27_emotes_build.py`, `e27_emotes_gate.py`, `e27_emotes_test.py`

## Hooks the integrator must add
Optional, log only (full text in HOOKS.md): one line after the `CT500 emote` log in bridge_front.py CT_EMOTE branch plus `import e27_emotes_gate as e27em`. No host hook. Add `OF_E27_EMOTES` to the suite runner unset list if the hook is added.

## Switch
`OF_E27_EMOTES=1` (default off; `gate.describe` raises PermissionError when off).

## Playable after integration
0 new. The 14 use-emote quest steps (emote ids 11,12,23,30,41,59) already run through the existing E26 path; this lane only cross-checks them (all ids present in the sheet; only 59 帝國式軍禮, quests 66057/66540, has a nonzero UnlockLink). Needs live measurement: do /dance(11) at an NPC, emote 59 without unlock, /cry with no target, read the OF log (CT500 +0x18 target, whether C2S 994 arrives, whether 59 is selectable). Not claimed from code.

## Checks run (scratch only)
- `git apply --check` OK; real apply in fresh scratch repo OK.
- `e27_emotes_test.py` in the applied tree with tools/store and quest definitions copied in: all OK incl. "stored catalogue equals re-derived sheet" -> `E27 EMOTES CHECKS PASSED`. Without tools/store: SKIP lines and PASSED.
- Independent spot-check against Emote sheet col 0 via local_excel.py: 14 entries (10 random + 11,12,59,180), 0 mismatches.
- Not run: client, host, suite runner.

## Conflicts with other lanes
None by id/path (grep over all lane patches and HOOKS for e27-sys-emotes, e27_emotes_*, OF_E27_EMOTES, CT500 hook text: only this lane). The bridge_front.py edit point is shared territory with other front hooks; add the line at integration time, one line, no overlap found in other HOOKS.md files.
