# wire-mounts-minions READY (2026-12-12, checked at HEAD 54c880c4)

**Verdict: ready.** This is default-off wiring that fixes a rules defect: AI members are not released on swim or dismount. It passed engineering checks only. No client behaviour has been observed.

**Codex version:** none. There is no work/codex/takeover2/wire-mounts-minions.

Codex has a different alternative, `work/codex/systems/handoff/default-off/mounts.patch`. It adds a Water overload with releasePartyMounts and edits the shared RunService.Travel.cs and Travel.Checks. **Choice: keep ours.**
- Ours adds new files only.
- Ours also releases and reports the own-mount members, while Codex's reports passengers only.
- Ours also fixes Dismount's `released`.

Apply only one of the two, never both.

## Patch

`FINAL/wire-mounts-minions-FINAL.patch` is identical in content to `../wire-mounts-minions.patch`; only the index lines differ. `git apply --check` passes at 54c880c4. Its sha256 starts with 367353ba8d397c4f.

Files it adds:
- src/Reimagined.OriginalFront/E27/E27MountsMinionsHost.cs
- src/Reimagined.OriginalFront/E27/E27MountsMinionsChecks.cs
- work/original-client-run/e27_mounts_minions_front.py
- work/original-client-run/e27_mounts_minions_replay_test.py
- work/original-client-run/e27_mounts_minions_hook_test.py

`harness/` is lane tooling and is not part of the patch.

## Hooks the integrator adds

The full list is in `FINAL/HOOKS.md` and `FINAL/apply_final_hooks.py`, unchanged from the lane HOOKS.md.

**Program.cs**
- H1 replaces `if (travelHost.Handle(m) is { } travelAnswer)` with the `E27MountsMinionsHost.Wrap(...)` form.
- H2 goes after `TrialMoveChecks.Run(a, dir, Check);`.
- wire-teleport FINAL H3 inserts its guard two lines above H1. The two compose: the guard runs first, then Wrap.

**bridge_front.py**
- F1 adds the import before `try:   # E17 flight / dive / pillion`.
- F2 adds the water-result line before `if op == 'water' and meta.get('dive') ...` in `r_travel_result`.

**run-suites.sh**
- Add `OF_E27_MOUNTS_MINIONS` to an `unset` line.

## Switch

`OF_E27_MOUNTS_MINIONS=1`. Unset means off. With the switch off, the wrapped answer is byte-identical to `travelHost.Handle(m)`; this is checked.

## Playable after integration: 0 new content

This changes the rules state of already-playable mounting: members get off when the rider swims or dismounts. It does not change any quest, duty or item. Client effect still needs live measurement.

1. **Swimming while mounted.** Does the client dismount itself on CT 608, or does it need AC 930 / ACS 915 / Conditions? CT 608 is not in the packet docs. Live test: territory 140, mount 4 「古卜」, walk into water.
2. **AC 930 from an NPC member (U-P2).** Does it release a pillion seat or the member's own mount? Live test: switch on, recruit 2, Mount 34 「大陸行鳥」, `travel seat`, walk into water.
3. **Alight then Water writes 2-3 save operations.** A crash between them is believed harmless, because travel-sync clears the session at login. This is INFERRED.
4. **Minion after relog.** It lives in front memory only. Original behaviour is unknown.
5. **Minions with OF_STORE off.** CT 102 is unanswered. Decide whether minions need their own switch.

## Checks run (scratch copy of HEAD outside the repo)

- `git apply`, alone and with the other three wire lanes, then the hooks. Every anchor was unique.
- `dotnet build Reimagined.OriginalFront`: lane alone 0 warnings / 0 errors. All four lanes with hooks: 0 / 0.
- Scratch harness on the hooked OriginalFront: `E27MountsMinionsChecks.Run` gave 13/13, and the switch was unset again afterwards.
- `e27_mounts_minions_replay_test.py`: 8 tests OK. This needed work/lane-flight from HEAD for `flight_packets`.
- `e27_mounts_minions_hook_test.py` with F1/F2 applied: E27-MM-HOOK 6/6.
- `test_travel_front.py`: 28/28 hooked. The full set of 54 existing front tests gives 33 passing in both the unhooked and the hooked tree, with the same return codes. The other 21 fail identically for environment reasons, mainly no `state/`.
- Name spot-check (local_excel): Mount 34 「大陸行鳥」, Mount 4 「古卜」, Companion 1 「微炸彈」 and Companion 2 「自走人偶001號」 all match.
- Not run: the full Bridge `--self-test` (it needs `state/`), run-suites.sh, the client and any server.

## Review notes (not applied)

- If `handle()` returns null after the alights, the release is not reported to the front.
- The harness stays lane-only.

## Conflicts with other lanes

- No other lane defines the new files, the `E27MountsMinions*` types or the switch. sys-mounts only mentions the switch name; its `mount_rules.py` has no caller and is not used here.
- Same defect, different fix: Codex `mounts.patch`, as described above. Pick ours.
- Shared anchors:
  - `TrialMoveChecks.Run` (wire-gold-saucer, wire-repair-materia)
  - the travel case (wire-teleport H3)
  - `r_travel_result` (wire-teleport F2, which is inside `if op == 'teleport-query':`, a different branch)

  All compose; four lanes were built and tested in one tree. wire-teleport itself was not applied in that tree, only its anchors were read.
