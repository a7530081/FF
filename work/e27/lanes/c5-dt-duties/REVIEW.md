# REVIEW: c5-dt-duties (2026-12-12, read-only)

Verdict: **integrate** (two nits, neither blocks).

## Checks
- `git apply --check c5-dt-duties.patch` at HEAD 883b2545: OK. 14 files, all `--- /dev/null` (new), all under `data/original-client/duties/e27-dt/`. No existing file touched.
- Inert: registry and docs `registered:false/enabled:false`, `finalDeathBinding:null`; the checker and tests assert it. Nothing in `src/` enumerates `duties/e27-dt` (ClientDuties reads `duties/index.json`, DutyHost/Program read `director-{cfc}.json`).
- Private data: no user-profile paths. The only absolute path is the default TC install sheet folder in `check_e27_dt.py` (`E27_TABLES` override), the same convention as `tools/check_duty_data.py` and the HW/SB lanes. The checker rejects `D:` paths in the data.
- Network/process: none in the patch or the builder (no socket/subprocess/http).
- Names spot-checked against the installed TC sheets (local_excel.read_sheet):
  - BNpcName 15/15 verbatim (12711 12705 12728 12695 12729 13610 13749 13974 12854 13861 14093 with trailing space, 12752, 12881/12882 both 佐拉加, 13029).
  - BNpcBase ModelChara and rank 15/15 as stated (16741 3952/2, 16825 3952/0, 16761 2751/0, 16670 3506/2, 16826 4219/2, ...).
  - ContentFinderCondition names 14/14 match the tcName values (including the held 831, 995, 984).
  - Duty Support ENpcResident names 46/46 match.
- Stage semantics: `data/story/msq/quests/70427.json` has the 5010000 pseudo-listener in seq 1, which matches `acceptedAtSeq 1 -> advancesToSeq 2` and the way `DutyQuestResults.cs` matches `progress.Seq` against `clearSequence`.
- Codex: supersedes work/codex/dt-base/duty-results. The stages were re-derived from data/story and nothing was copied unverified. No second rule set: same format as c5-hw/c5-sb, separate CFCs.
- Multi-human: none. Parties are filled with Duty Support NPCs.
- Tests: 12 unittest cases with real assertions (default-off, held have no file, mutation selftest, replay credits only the final body once at the accept stage, two duties on one quest for 70840 and 70907). Not run here (read-only review).
- STATUS.md: honest. It states engineering data only, nothing played, and the holds and 要改 items are explicit.

## Nits (optional)
1. The `check_e27_dt.py` docstring says `Run: ... check_e27_sb.py`; it should name `check_e27_dt.py`.
2. The cross-lane 要改 (the c5-hw/c5-sb `replay()` credits one stage early) is still open. Track it in those lanes. It does not affect this patch.
