# walk_arr: offline 2.0 chain walker (E27 lane tool-walker)

Engineering only. The walker plays new characters against the **real rules host** (`Reimagined.OriginalFront`, the same `Program.Main`
plus `Bridge.Serve` the live route runs). It never uses the game client. A pass here says nothing about what the client shows.

## What it does

For each start class it does the following:
- It builds the target list from data: `msq-arr.json` `routes[city]` and the class file's `order[]`.
- It starts its own host child with these settings:
  - an ephemeral 127.0.0.1 port, never one of 54992-54996, 17431 or 17480;
  - a temp `--state`, refused when it is inside the repo;
  - inherited `OF_*` dropped, then a switch profile applied;
  - a `--seconds` cap.
- It creates the character with the charamake `select`.
- It walks the quests in level order, using only messages the Python front sends:
  - `quest-op` accept, talk, interact, emote, hand-over, complete, battle-enter and intro-todo;
  - `emote`, `aetheryte-op`, `zonejump` (client 527), `teleport` / `travel-op teleport-commit`;
  - `pos` + `command auto on/engage` for real kills, `command recruit`, and `duty-op register/commence`;
  - `inv-op` for the soul crystal.

Every refusal is the host's own reason, recorded verbatim.

## Normal flow and aids

These are two separate columns:
- **normal**: no TEST AID was used up to and including this quest.
- **aided**: after a break the walk continues with labelled aids, so later quests are still evaluated. The aids are `quest-grant`, `setlevel`, `travel to`, `test questkill`, `qb win` and `duty clear`.

`frontServed` (coverage-arr.json) is a separate column. The walker bypasses the front's routing, the client's markers and proximity.

## Level gates

When the next quest's level is above the character's, the walker first fights monsters of its level (spawns/*.json ambient groups) for `--grind-seconds`. Then it applies `setlevel` (an aid). The EXP shortfall is computed with the host's project rule 100 x Lv (`RunService.CareerExperienceToNext`). It is labelled INFERRED.

## Run

    set WALK_ARR_DLL=<private artifacts>/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll
    python -I -B -X utf8 tools/claude/walk_arr/walker.py --dotnet <dotnet.exe> --out <dir outside data/ and state/> [--classes THM,PGL] [--profile live3|all-on|default] [--no-aids]
    python -I -B -X utf8 tools/claude/walk_arr/check_walk_arr.py [--live]

Without a DLL, walker.py prints SKIP and exits 0.

Profiles:
- `live3` (default) is the session-B switch set of work/e28/live3.md plus Play-Trial.cmd lines 4-8.
- `all-on` is `live3` with `OF_QUEST_BATTLE=instance` and `OF_ROOM_WARP=1`.

Outputs in `--out`:
- `walk-report.md`;
- `walk-all.json`;
- per class `walk-<CLS>.json`, `host-<CLS>.out` (the host console) and `transcript-<CLS>.jsonl` (both directions, without hp/move/cast noise).
