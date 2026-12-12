# live-replay-notes: what test_live_replay.py replays and what it cannot

Test file: `work/original-client-run/test_live_replay.py` (39 counted checks, 1 pending-capable). Run: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 test_live_replay.py` from `work/original-client-run`. It does not read the (git-ignored) logs; every payload is hard-coded with its log line. Logs: log1 = play-1797085638-front.log, log2 = play-1797087540-front.log, log3 = play-1797094550-front.log.

Labels: MEASURED-log = the expected bytes are the front's own SEND lines (first 16 payload bytes only: the log keeps 64 bytes of a bundle). MEASURED-live = work/e26/live/enter.md says the owner saw it. INFERRED = synthetic input or code reading. The test proves "the front still answers as it did when the client behaved", never client behaviour.

## What is replayed (engineering checks only)

| Area | Source | Check |
|---|---|---|
| EnterTerritory 506 in 182, arg = territory id | log3:1889-1893, log1:265-269 | 1.1-1.9: EventStart/EventFinish bytes, arg 0xb6, Conditions 792 (BridgeConn level), OF_OPENING_ENTER set explicitly to `arg` (also `off` = arg 0 as INFO) |
| Talk -> 66130 scenes 0,1,2 | log3:2082-2178, 2379-2574 | 2.1-2.2, 2.6-2.8 |
| accept [1] vs decline [0] | log3:2104 (decline), 2532 (accept) | 2.3-2.5: decline never accepts (hard), decline ends at once (**pending-capable**, see below) |
| scene 4 flags 0xC02 (OF_QUEST_SCENE_FLAGS=1), hand-in | log3:3044-3246 | 3.1-3.5 incl. control without the switch |
| intro quest 66105 chain, objective credit, NpcTrade [1] | log3:3612-3750, 5560-5690, 6454-6490, 10125-10200 | 4.1-4.11 |
| NpcTrade without the item | none (cancel not done live, enter.md:55) | 4.12-4.13 INFERRED synthetic (count 0 on op 710, [0,0,0] on op 486) |
| zone-line client packet decode | log3:7770-7781 | 5.1 (decode only) |
| single-part TC names | log1:88, log2:61 | 5.2-5.3 |

Status when written: the working tree already carries the decline fix (scene_flow.py modified), so 2.5 prints `PASS (fix present)`. Verified against `git show HEAD` copies of scene_flow.py and event_flow.py in a scratch directory: 2.5 prints `PENDING` and the file still exits 0 (38/38 counted). The default `OF_OPENING_ENTER` is irrelevant to the file (set explicitly).

## What could NOT be replayed offline, and why

1. **Whether the client accepts any of it.** The test compares bytes with what the front sent; that the client then played the scene, hid the HUD (0xC02), skipped on Space, or showed the tick is MEASURED-live only for the items listed in enter.md:55 and :143. EventPlay beyond byte 16 (flags, param count) is not in the logs, so only the flags field is asserted, and from the front's own note (log3:3049-3051), not from client reaction.
2. **Real rules host answers.** The .NET host is not started. The model answers accept(66130) with seq 255 / acceptJob 2 because the logged UpdateQuest shows that; the real answer is not in any log (the rules logs hold only travel and sprint lines). If the host changes its reply, this test will not notice.
3. **Zone lines and arrival.** The 527 answer is a rules `travel-result` (log3:9698: territory 131, `unknown-exit` at log rules:38) followed by InitZone / PrepareZoning / weather / FFXIV zone-in packets and an EventFlow rebuild per territory. Only the client packet decode is checked (5.1); the travel op, the reply and the zone-in packet set need the host and a connection object.
4. **OF_OPENING=1 behaviour.** Set in the env as live, but its effect (the 66105 accept moving the player to 130 at the same coordinates, enter.md:55 steps 6-7; rules log line 32 "OPENING exit") is a rules-host decision plus a front travel step; not replayed.
5. **Cutscene timing and return carriers.** The test sends the returns immediately. The 10-second-plus cutscene 188, the SCENE hold on/off lines, the watchdog / hard limit (`CUTSCENE_HARD_LIMIT_S`), and the choice of carrier (op 486 with 3-4 values vs op 710 with 2) are replayed only as the exact hex the client sent; their timing and the "tail [0, 0] stripped" behaviour are not asserted (notes are not compared on purpose: other agents edit them).
6. **Conditions 792 / UI release as seen by the client.** Only the 16 zero bytes on the wire are checked (1.9). Whether the client really leaves the event state is live-only.
7. **The decline in the first session and the baseline arg 0.** The arg-0 answer is checked only as the `off` mode output (INFO 1.7/1.8); the client-side fact "no Talk in 182 with arg 0" is live-only (enter.md:55).
8. **NpcTrade cancel.** Never done live; 4.12 uses invented payload shapes (count 0 / [0,0,0]). The real cancel carrier and shape are still OPEN (M2).
9. **Names.** Only `name_problem` is called. The ReserveName/Create packet decode, the state file, the world list and duplicate-name handling (`taken`) were not replayed. 5.3's bounds are not pinned (12 characters / 31 bytes are an implementation choice); 5.2 uses a neutral two-character CJK string and the live character name.
10. **Other live-session content** (sprint seq 1-4, 66069 on the way, aethernet, mounts, hit timing, duty) is out of this file's scope.

## Risks for whoever edits the tree

- 4.x chains depend on the 66130 / 66105 quest data (playable.json, intro-tour.json, scenes) and on the NPC placement files of territories 130, 131, 182; a data rebuild that changes a scene plan makes these fail on purpose.
- 1.9 builds a `BridgeConn` by hand (as test_opening_enter.py does); if `bridge_front.py` gains a required attribute the check prints `SKIP` instead of failing (it does not count).
- The file pops every `OF_*` environment variable at start and sets the second-session switches; run it in its own process (the suite runner does).
