# REVIEW: c5-sb-duties (2026-12-12, read-only)

Verdict: **integrate**

## Checks
- `git apply --check c5-sb-duties.patch` from the repo root: OK. 11 files, all `new file` under `data/original-client/duties/e27-sb/`. No existing file is touched. The lane `src/check_e27_sb.py`, `src/test_e27_sb.py` and `register.json` are identical to the patch copies (line endings aside). The empty `src/Reimagined.*` folders in the lane are harmless leftovers.
- Inert: all 8 cfc files have `enabled:false`, `registered:false` and `finalDeathBinding:null`, and boss placement is OPEN. `register.json` has `enabled/registered:false`. Nothing at HEAD reads the subfolder:
  - `DutyQuestResults` uses a non-recursive `EnumerateFiles`, and its only callers are under `work/codex`.
  - `DutyHost` reads `clear-exp.json`.
  - `ClientDuties` reads `index.json`.
- Paths and private data: the only absolute path is the env-overridable default `E27_TABLES`, which points to the read-only TC `named_tables/exd`. It is identical to c5-hw-duties and to `tools/job_audit`. No user names, no `C:\Users`, no network, socket or process code. The checker rejects `D:` paths in the data, and a selftest mutation proves it.
- Names: I independently checked these against the installed TC sheets with `tools/job_audit/local_excel`. All matched verbatim.
  - 22 BNpcName Column0 entries: 6074, 6155, 6205, 6268, 6039, 6910, 5640, 7225, 7672, 6221, 6385, 7857, 7858, 7861, 7859, 5954, 6183 右翼, 6184 左翼, 6173, 6180.
  - 12 CFC names: 238, 239, 240, 241, 242, 243, 247, 263, 279, 537, 585, 611.
  - 11 quest names: 68005, 68043, 68060, 68080, 68089, 68500, 68610, 68680, 68025, 68068, 68719.
  - STATUS writes "右翼 7178 / 左翼 7179". Those numbers are BNpcBase ids; the matching name rows are 6183 and 6184, and the cfc-240 data has them right.
- Checker and test: in a scratch apply (outside the repo, with `E27_REPO` set to the repo), `check_e27_sb.py --selftest` gave 8 files, 0 issues and 12/12 mutations detected. `test_e27_sb.py` ran 8 tests, OK. The checker re-derives the clear steps from `data/story/msq/quests`, re-reads the names from BNpcName and requires a rank-2 non-helper final body.
- Codex: `sb-base/duties` is not applied, and its clear steps and boss names are re-derived rather than copied. Its layout and coffer candidates stay unadopted. STATUS states this honestly.
- Duplication: no other lane writes SB duty files.
  - x-sb-1 and x-sb-3 only list `duties/cfc-238.json` / `cfc-247.json` as an OPEN blocker. Those blockers stay valid while these files are inert.
  - c5-sys-weather-time mentions cfc 239 as a field only.
  - The schema and death-credit rule are shared with c5-hw-duties, so there is one rule set.
- No multi-human features. Companions are recruited AI by role, and STATUS marks that as an owner decision.
- STATUS.md is honest: engineering data only, nothing played, INFERRED and OPEN items labeled. It lists the held duties (585, 243, 263, 611), the CFC 59 cross-credit and the 15 solo battles with what is missing.

## Nits (non-blocking)
- STATUS section 4, row 240: write "右翼 6183 / base 7178, 左翼 6184 / base 7179" so the numbers are not read as BNpcName ids.
- The checker sheet-checks only the 8 bound files, not the `heldOrOpen` / `soloBattlesOpen` names. I spot-checked the held names: OK.
- For the integrator, from the c5-hw-duties review: `DutyQuestResults` keys by cfc. The 68089 cross-credit (247 and 239) is two different CFCs, so it is fine. A later CFC 59 / 68025 contract would collide with the ARR CFC 59 contract unless the key becomes (cfc, quest).
- For lane duty-1: correct the IC 57/58 reading as described in section 6.
