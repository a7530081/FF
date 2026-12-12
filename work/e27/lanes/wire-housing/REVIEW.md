# wire-housing review (read-only, 2026-12-12)

Verdict: **integrate** (one optional nit below).

## Checks

- `git apply --check wire-housing.patch` from the repo root: OK. `--stat`: 4 new files, 571 lines, no modified files:
  `src/Reimagined.OriginalFront/E27/HousingHost.cs`, `work/original-client-run/e27_housing_{front,replay_check,check_data}.py`.
- Inert / default-off: `HousingHost.FromEnvironment` returns null unless `OF_HOUSING=1`. The front's `on_client` reads the switch on every call and does nothing when it is off. Nothing calls the new code until the HOOKS.md lines are added. The replay and data checks are named outside `test_*.py`, so the suite does not pick them up yet.
- HOOKS.md anchors exist exactly once in HEAD:
  - Program.cs:113 `private RoomWarpHost? roomWarps;`
  - Program.cs:812 `case "raise-answer":`
  - Program.cs:4359 `RangeRoomChecks.Run(a, dir, Check);`
  - bridge_front.py:93 `try:   # E26-stations`
  - bridge_front.py:971 `rwp.on_client(self, op, p)`

  B2 goes at 8 spaces after that line, outside the `if rwp` block, which is correct.
- The `RoomWarpState`/`RoomWarpPorts` signatures in RoomWarpHost.cs:19/25 match how HousingHost uses them. `ArriveTravel` and `Say` exist on Bridge.
- No network or process code. The front only calls `bridge.link.send` (the existing rules-host link). The replay check uses fake objects and opens no sockets.
- No private data in the patch. The only absolute paths are the TC asset and schema roots under `D:/Download/FINAL FANTASY XIV TC/...`. These follow the existing repo convention (level_packets.py, weather_front.py, tools/job_audit/*). The data check only reads them.
- No double handling. room-warps.json has none of the 6 rows (grep count 0). No other front or host file references travel/warps.json or 131160.
- The checks assert real things:
  - C#: 3 switch cases and 15 decision cases, each checking the reason, the arrivals, and the say/log counts.
  - Replay: whether a message is sent for each of 11 clicks; zoning, no-link and malformed input; JSON equality with the C# case lines; table parity between front and host; byte-identical client packets through the bridge with the hooks applied.
  - Data: every row, name and point is re-measured, with an EXH hash check against the schema.

## Spot-check against the local TC sheets (independent reader, tools/job_audit/local_excel.py, generic columns), 26 entries, all match

- PlaceName (via TerritoryType): 339 海霧村, 340 薰衣草苗圃, 341 高腳孤丘, 641 白銀鄉, 979 穹頂皓天.
- TerritoryType TerritoryIntendedUse (Column19):
  - value 13 = {339, 340, 341, 641, 979} exactly;
  - value 14 = the 38 interior rows listed in HousingHost.Interiors, exactly.
- ENpcResident: 1000868 雷雷納斯, 1005656 船夫, 1007999 艾芙莉・斯帕羅, 1031682 托梅林.
- Quest: 66750 海霧村的碧海屋, 66749 高腳孤丘的奢華屋, 67783 絕命怒嚎.
- Warp questions: 131148 要進入這間房屋嗎？, 131149 要離開這間房屋嗎？. Neither row has a destination territory or a PopRange.
- WarpLogic: 6 WarpHousingEnterHouse, 7 WarpHousingExitHouse.
- Warp destination territory, PopRange and WarpCondition: 131160 (339, 4664433, 25), 131150 (340, 4549235, 1), 131162 (341, 4656744, 26), 131395 (979, 8901544, 51).
- WarpCondition first required quest: 25 = 66750, 26 = 66749, 51 = 67783, 1 = none.
- warps.json holders: territories, instances 2470161 / 4506682 / 4665779 / 8141157, positions and required quests all match the host table. 131148 and 131149 have no holders.
- s1h1 markers, PopRange 4664433: (-64.06637, 2.066447, 93.60965), yaw atan2(m8, m10) = -3.14159. This matches the host's Mist destination.

Nothing is invented. The OPEN cases (house enter/exit, the 340/341/979 points, ward instance, claim/purchase) are refused in code with their own reasons and move nothing.

## STATUS.md honesty

The scratch-only runs, the not-run items (client, whole self-test, suites) and the MEASURED/INFERRED/OPEN labels agree with the code and with what I measured. It says plainly that ArriveTravel refuses 339 because 339 is not served today.

## Nit (optional)

- STATUS.md line 69 contains the absolute scratch path `C:/Users/<user>/AppData/Local/Temp/...`, which includes the username. It is lane notes only and not part of the patch. Replace it with "session scratchpad" if the lane notes are committed.
