# REVIEW replay-real-host (read-only review, 2026-12-12)

Verdict: integrate-after-fix (minor).

- git apply --check passes. Six new files only: tests/Reimagined.ReplayHost (csproj, Program.cs) and four work/original-client-run/*.py. No edits to existing files. No absolute user paths or private data in the patch.
- Inert by default: the replay test SKIPs (exit 0) unless FFXIV_REPLAYHOST_DLL is set. The host refuses a --state under <root>/state. No fallback DLL, so run-suites.sh never starts it. The stdio host has no listener.
- Process and network code exists, but only in the test harness. The Python kit spawns the host with subprocess, and SocketHost is opt-in (REPLAY_TRANSPORT=socket). It uses an ephemeral 127.0.0.1 port with a reserved-port guard, and the lane never ran it. Acceptable for a test kit. The owner should decide whether to keep unexecuted SocketHost code.
- Names: the patch holds only numeric ids and hex payloads, with no localised text. Spot-checked in data/original-client: quests 66130, 66105, 66106, 66104 and NPCs 1003987, 1003988, 1001286, 1003908 (npcs/182, 130, 131 and the quest definitions). 8 of 8 found. Zone-jump ids, aethernet ids and the log line numbers come from git-ignored logs and could not be checked here. The lane says it read them. The plan quotes them.
- Values are cited to log3/rules.log line numbers. The two synthetic payloads (RET_66105_S4_EMPTY, RET_66105_S4_ZERO) are labelled INFERRED. The tests assert real content (K8 compares each payload with the copy in test_live_replay.py).
- STATUS.md is honest: engineering only, SocketHost not run, host built from HEAD src, 2 PENDING items.

Fixes before integrating:
1. live_replay_data.py duplicates the payloads of test_live_replay.py. Keep K8 and make test_live_replay.py import the data file later.
2. Drift finding R12 (the 66130 completion sends UpdateInventorySlot) needs a follow-up edit to test_live_replay.py 3.4, owned elsewhere.
3. run-suites.sh must build the ReplayHost project and set FFXIV_REPLAYHOST_DLL, or the replay stays permanently SKIPPED.
4. Consider removing or fencing SocketHost until it has been run once.
