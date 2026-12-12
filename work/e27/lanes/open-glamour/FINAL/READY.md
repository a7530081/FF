# READY: open-glamour (2026-12-12, HEAD 147766fd)

## Verdict
**ready-data-only.** Inert dossier, builder and checker. Every quest `offer:false`, the unlock-link grant `defaultOn:false`.

## Codex version
**Partly: data merged, code kept ours.** `work/codex/takeover2/open-glamour/` has `replacement.patch` (glamour-dossier.json + register.json only, no builder, no checker). I verified the claims against local data:
- Its glamour-dossier.json is byte-identical to ours (34104 bytes). Reason: nothing to take; ours also has the builder and a checker (quest, NPC, shop, sheet joins and a closed-register assertion), which Codex dropped.
- Its register.json has the same content as ours (4 quests with the same closedBy lists, link 15 via ACS 41, trigger quests 66957/68553, prism box 2009439 unplaced); only the JSON layout differs (pretty-printed). Reason: keep ours (compact, one line per quest).
- Codex's fix for REVIEW's path finding was to remove the builder. Ours keeps the builder but removes the path (below). Reason: the rebuild comparison is the only proof the dossier still matches the sheets.
- Codex's verify.py (pins a source hash, no code import) is a proposal tool, not adopted into the repo.

## Fixes applied (REVIEW integrate-after-fix)
- build_glamour_dossier.py: the hardcoded `D:/Download/FINAL FANTASY XIV TC/...` default is gone. The sheets are read only when env `TC_EXD` is set; without it the builder refuses to write (a sheet-less dossier would differ) unless `--allow-no-sheets`.
- check_open_glamour.py: `--rebuild` without TC_EXD prints a NOTE and skips the rebuild compare instead of reading a built-in path.
- Output with TC_EXD set is byte-identical to the previous dossier (verified with cmp).
- The reviewer had not run the checker; I did (below).

## Files the patch adds (4 new, edits nothing)
`FINAL/open-glamour.patch`, SHA-256 4aec5411362576e822ba4aefa1ebaafafe0b5ef48bb55a5930ba9da60f31234c, LF:
- data/original-client/e27-open-glamour/build_glamour_dossier.py
- data/original-client/e27-open-glamour/check_open_glamour.py
- data/original-client/e27-open-glamour/glamour-dossier.json
- data/original-client/e27-open-glamour/register.json (copy in FINAL/register.json)

## Hooks the integrator must add
None. No HOOKS.md. Keep the path `data/original-client/e27-open-glamour/glamour-dossier.json`: c5-sys-glamour/FINAL/register.json points at it.

## Switch
None (data).

## Playable after integration
**0 now.** Would make 4 quests playable with capabilities: 68553 華麗的投影世界 and 68554 美與幻影的秘笈 (West Thanalan, reachable today as to NPC spawns) and 66957 身著幻影的男人 / 66958 出售幻影的男人 (Mor Dhona 156: NPCs not served there). Still needed: server grant of UnlockLink 15 on completion (ACS 41 {15,1}; wire exists, no hook), event-item trade-multi data for 福爾克琳德 (2002416/2002417/2002407), shop quest gates (RunService.Quests.cs:308 not enforced), placement of EObj 2009439 投影台 (none in npcs/*.json) and the Mirage/Glamour Dresser packets and containers, SpecialShop 回收幻象棱晶 routing. Live measurement: does the client enable 武具投影 from link 15 alone; which packets the prism box sends.

## Checks run (scratch apply with autocrlf off, outside the repo; venv python -I -B -X utf8)
- `git apply --check` from the repo root at HEAD: OK (also for Codex's replacement.patch; the two cannot be applied together).
- Real apply in an empty scratch directory: OK; `check_open_glamour.py --rebuild` with REPO_ROOT=repo and TC_EXD set: OK (quest/NPC/shop/sheet joins, closed register, rebuild equal). Without TC_EXD: OK plus the skip NOTE. Builder without TC_EXD: exits 1 as designed.
- Not run: .NET, game, any server.

## Conflicts with other lanes
No shared id in any register.json except c5-sys-glamour, which mentions 66957/68553 and consumes this dossier (no overlap; pointer only). side-north holds definition files for 66957/66958 and side-thanalan for 68553/68554 under their own quests/e27-side-* folders (HELD-UNLOCK, different paths). No path collision with any lane.
