# REVIEW: data-role-actions (2026-12-13, read-only)

Verdict: integrate-after-fix (minor, non-blocking; hooks H1-H9 are required for any effect).

- Applies: `git apply --check` OK. 7 new files only (2 data json, RoleActions.cs, RoleActionCatalog.cs, checks project x2, check_role_actions.py). No product file edited; hooks are in HOOKS.md (H1-H9, manual edits by integrator).
- Inert/default-off: INERT until hooks are applied, but NOT default-off afterwards. `OF_ROLE_ACTIONS=0` is the off switch; unset means ON (RoleActionCatalog.cs `!= "0"`). It deliberately changes JobSim goldens (MRD/WAR weave reprisal; STATUS discloses). Fix: either accept as intended default-on, or invert to opt-in.
- Absolute paths: one, `tools/job_audit/check_role_actions.py` DEFAULT_SHEETS = D:/Download/FINAL FANTASY XIV TC/... (read-only install, tool default only, overridable; same convention as existing audit tools). No user-profile paths in the patch.
- Network: none (no http/socket usage found).
- Names: spot-checked 18 verbatim against data/jobs/generated/*/actions.json: 浴血 牽制 親疏自行 真北 傷腿 傷足 速行 雪仇 昏亂 即刻詠唱 沉靜 營救 退避 醒夢 沉穩詠唱 加重(Status) 束縛(Status) 內丹; all present. (Status 加重/束縛 names rely on the lane's Status_0 read, not re-verified here.)
- Web-sourced/inferred: 浴血 fraction 0.25 labelled INFERRED with a consolegameswiki URL (current number unknown); range -1 -> 25 m INFERRED; PvP-row rejection INFERRED; 速行 speed, 牽制 Lv98 15 s, 傷足 auto-attack stop, boss immunity labelled OPEN and not modelled. Nothing silently invented.
- Tests: 16 checks use Check(...) with assertions on grants, level gates, lifesteal value, refusals, switch-off; not tautological. Lane's own run was in a scratch copy (16/16, JobEngine 55/55); not re-run here.
- STATUS honest: states engineering checks only, game not run, client status icon unverified, 2 Combat.Checks failures pre-existing scratch-only, golden diffs disclosed.
- Caveat for integrator: golden updates for roles/starters needed; the 0.25 lifesteal is a guess to re-verify.
