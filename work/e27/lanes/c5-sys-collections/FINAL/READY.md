# READY: c5-sys-collections (2026-12-12)

**Verdict: ready-data-only** (inert library + sightseeing data; no hook exists because no packet is documented).

**Version chosen:** ours. Codex `solo-round2/collection` (Collection.use_roll orchestrion rule) is NOT used (no work/codex/takeover2 version exists for this lane). Reason: the store lane already owns roll use with real data (data/original-client/store/unlock-items.json, ACS 919); Codex's extra name check would refuse 39 of 772 real rolls (STATUS, measured earlier, not re-measured here).

## Files in FINAL
- `c5-sys-collections.patch` (regenerated against HEAD f61df076, 3 new files, `git apply --check` from repo root OK), `HOOKS.md`, `register.json`.
- Change vs the lane's first patch: checker no longer hard-codes 772 store rolls (asserts >0, spot-checks 36374 -> row 502 / ACS 919 only if present) so a store-lane data refresh cannot break it. Nothing else changed.

## Files the patch adds
- `data/original-client/e27-sys-collections/sightseeing.json` (340 Adventure rows)
- `work/original-client-run/e27_collections_rules.py`
- `work/original-client-run/e27_collections_check.py`

## Hooks the integrator must add
None. Optional: add `python -I -B -X utf8 work/original-client-run/e27_collections_check.py` to the offline Python test list (needs data/original-client/store/unlock-items.json).

## Switch
`OF_COLLECTIONS` (default off; `try_log` raises PermissionError when off). Nothing calls it.

## Playable after integration
0. No quest/duty/item becomes playable. Orchestrion rolls are not touched (store lane). The 340 探索筆記 (sightseeing) entries stay unreachable until the owner measures the live packet (below).
Needed: live measurement - perform emote 張望 (22) at 阿斯塔利西亞號海盜船 during ET 18:00-04:59 and capture the emote request and any server reply; check whether the client shows the entry in the log. That settles packet, PlayerSetup bit offset, radius meaning, weather source.

## Checks run (all in scratch outside the repo; no game, server, suite runner)
- `git apply --check` from repo root: OK. Real apply into a fresh scratch git repo: OK.
- `e27_collections_check.py` in the applied scratch tree (store data copied in): `PASS ... 340 sightseeing rows (21 overnight) ... 772 orchestrion rolls`.
- Independent name spot-check against the installed TC sheets (tools/job_audit/local_excel.py: Adventure strings, PlaceName col 0, Emote col 0): 12 entries (10 random + first + last), 0 mismatches. First row 梭魚碼頭 / 利姆薩・羅敏薩 / 張望.
- Not run: client behaviour (none claimed).

## Conflicts with other lanes
None. No other lane's patch defines `e27-sys-collections`, `e27_collections_*` or `OF_COLLECTIONS`. Overlap is by topic only: store lane (OF_STORE) owns orchestrion rolls, mounts/minions/facewear live in store/mounts lanes. Position gate (`distance <= Level.Radius`) is INFERRED and probably stricter than the game; decide before wiring.

## Owner decisions still open (defaults taken)
Sightseeing log stays off; duplicate-roll policy follows the store lane; weather gate required until a local source exists; McGuffin mapping open.
