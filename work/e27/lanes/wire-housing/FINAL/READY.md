# wire-housing READY (2026-12-12, checked at HEAD 54c880c4)

**Verdict: ready** (default-off wiring; engineering checks only, not run in the client or against a live host).

**Codex version:** none. There is no work/codex/takeover2/wire-housing. work/codex/takeover2/sys-housing is a different lane: a Python rules library under tools/systems_pack/housing that shares only the `OF_HOUSING` name and has none of this lane's Warp rows. Our version is used unchanged.

## Patch
`FINAL/wire-housing-FINAL.patch`, regenerated in scratch from the applied files with LF line endings. Its content is identical to `../wire-housing.patch`; only the `index` lines differ. `git apply --check` from the repo root passes at 54c880c4. The sha256 starts with b0bef8fa3659e364.

Files it adds (new files only):
- src/Reimagined.OriginalFront/E27/HousingHost.cs
- work/original-client-run/e27_housing_front.py
- work/original-client-run/e27_housing_replay_check.py
- work/original-client-run/e27_housing_check_data.py

## Hooks the integrator adds
The hooks are listed in `FINAL/HOOKS.md` and in `FINAL/apply_final_hooks.py`. They are the same lines as the lane's HOOKS.md and apply_hooks_to_copy.py.

- Program.cs: 3 lines.
  - The `housingHost` field goes after `private RoomWarpHost? roomWarps;`.
  - The `housing-warp` case goes before `case "raise-answer":`.
  - `E27.HousingChecks.Run(Check)` goes after `RangeRoomChecks.Run(a, dir, Check);`.
- bridge_front.py: 2 lines.
  - `import e27_housing_front as ehs` goes before `try:   # E26-stations`.
  - `ehs.on_client(self, op, p)` goes after `rwp.on_client(self, op, p)`.
- run-suites.sh: add `OF_HOUSING` to an `unset` line. Optionally add `e27_housing_replay_check.py` and `e27_housing_check_data.py`. The second one needs the TC sheets and the R10 schema.

## Switch
`OF_HOUSING=1`, off when unset. With only the front on, the message is ignored, because the Program.cs switch has no default arm.

## Playable after integration: 0

Only one click is ever accepted: 雷雷納斯 (ENpc 1000868, territory 129) to Warp 131160, then 339 海霧村. It also requires quest 66750 「海霧村的碧海屋」 to be done. Even then, Bridge.ArriveTravel refuses it because territory 339 is not served today. Every other case is refused in code. Each one still needs the following:

| Case | What it needs |
|---|---|
| 339 海霧村 | Serve the territory data, then a live zone-in to see whether the client accepts a plain zone into 339 and where it places the character. |
| 340 薰衣草苗圃, 341 高腳孤丘, 979 穹頂皓天 | Arrival points. Bake the f1h1 / w1h1 / r1h1 scene markers with the existing conversion tool (not a rescan). |
| House enter/exit (Warp 131148 「要進入這間房屋嗎？」 / 131149 「要離開這間房屋嗎？」) | A live capture of the door's Talk 766, plus interior zone-in evidence. |
| Ward instance number | No capability or measurement is identified yet. |
| Plot claim/purchase, furnishing, storage, estate persistence | No packet is documented locally. |

## Checks run (scratch copy of HEAD outside the repo)

- `git apply` into a fresh tree, alone and together with the other three wire lanes, then the hooks. Every anchor was unique.
- `dotnet build Reimagined.OriginalFront`: the lane alone gave 0 warnings / 0 errors. All four lanes with hooks also gave 0 / 0.
- A scratch harness on the hooked OriginalFront ran `HousingChecks.Run`: 18/18. `OF_HOUSING` was unset again afterwards.
- `e27_housing_replay_check.py`: 22/22 in the hooked trees. The bridge path is included: the client packets of the clicks are byte-identical with the switch off and on, and each click sends exactly one housing-warp.
- `e27_housing_check_data.py`: 17/17. It read the real `state/.../s1h1/scene/markers.json` read-only through a scratch wrapper; nothing was copied. It re-measures every Warp, WarpCondition, Quest, PlaceName and ENpcResident row, with EXH hashes against the R10 schema.
- Independent name spot-check (local_excel): ENpcResident 1000868 「雷雷納斯」, Quest 66750 「海霧村的碧海屋」 and Warp 131148 「要進入這間房屋嗎？」 all match.
- Existing front tests: 33 of 54 pass in both the unhooked and the hooked tree, with the same return codes. Of these, test_room_warp gives 40/41 in both trees; its one failure is the `--check` step, which needs `state/`.
- Not run: the full Bridge `--self-test` (it needs `state/`), run-suites.sh, the client and any server.

## Review nit

Applied: the absolute scratch path containing the user name in lane STATUS.md was replaced with "the session scratchpad".

## Conflicts with other lanes

- No other lane's register.json, patch or HOOKS.md defines Warp rows 131148, 131149, 131150, 131160, 131162 or 131395, the `housing-warp` message, or these file paths. room-warps.json has none of the six rows, so no click is handled twice.
- sys-housing and takeover2/sys-housing share `OF_HOUSING`. Their `HousingHost` appears only as a proposed name in ENTRY-SPEC.md; there is no code, and this class lives in namespace `Reimagined.OriginalFront.E27`. Both can be integrated together.
- Shared anchors: `roomWarps` field (wire-gold-saucer) and `rwp.on_client` (wire-gold-saucer). They compose; the combined tree built and tested.
