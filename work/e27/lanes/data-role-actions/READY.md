# data-role-actions: READY

**Verdict:** ready to integrate. The engineering checks pass. Client behaviour is unverified: it needs a live retest of 浴血 7542 at PGL Lv12 in a field (Confirm refuses outside a field world).

**Switch:** `OF_ROLE_ACTIONS=0`. It is on by default once hook H1 is in. With the switch off, checks confirmed:
- No new ability, grant or job-list widening is loaded.
- JobEngine.Checks and the JobSim roles/starters goldens are unchanged.

**What it unblocks:**
- work/e28/plan.md item 9 / live3 defect 7: the 浴血 `no-rule-ability` refusal.
- Role-action coverage: every role action of every loaded class/job has a rules ability at its TC sheet level, so it can be cast manually:
  - PGL, MNK, LNC, DRG, ROG, NIN, ARC, BRD, MRD, WAR, ACN, SMN, SCH and WHM
  - GLA, PLD, THM, BLM and CNJ, which were already complete
- AI companions get the same kit.
- With the optional H9: automatic 浴血 and 牽制.

**Integrate:**
1. Apply `role-actions.patch` (7 new files).
2. Insert H1-H8 from HOOKS.md (H9 is optional).
3. Run check_role_actions.py and Reimagined.RoleActions.Checks.
4. Run `JobSim roles --update` and `JobSim starters --update`. The drift is expected and limited to MRD/WAR 雪仇.

**Conflicts:**
- **Hooked files:** JobData.cs, Casting.cs, CombatWorld.cs, Enemies.cs (2), Healing.cs, Kit.cs (2) and RoleRotation.cs. Each gets a one-line insertion after a unique anchor, and no existing line is edited.
- **Overlap with the writer or other lanes:** suppose an ability for one of these actions lands in the hand catalogs. The loader then keeps the catalog's version, skips its own, and prints `ROLE-ACTIONS skip ...`; it does not fail.
  - That catalog ability needs this lane's status keys (`physicalLifestealFraction`, `outgoingPhysicalMultiplier`, `ignorePositionals`, ...) or it has no effect.
- **kit-RPR:** its rpr.bloodbath uses Status 1982 (the PvP row) with no lifesteal key. When RPR is integrated, prefer adding "RPR" to the melee.* abilities' jobIds and an RPR grant here.

**OPEN:**
- Bloodbath fraction: 0.25 is INFERRED, to verify.
- Peloton speed factor.
- 牽制 duration of 15 s at Lv98+.
- 親疏自行 slow of attackers.
- 傷足 stopping auto-attacks.
- Boss immunity to bind/heavy.
- Whether the status icon reaches the client.
