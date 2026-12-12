# data-role-actions: hooks for the integrator

## 1. Apply the patch

`role-actions.patch` adds new files only. Apply it from the repo root:

    git apply --check work/e27/lanes/data-role-actions/role-actions.patch
    git apply work/e27/lanes/data-role-actions/role-actions.patch

## 2. Insert the hook lines

Insert each single line below into the existing file.

- **Placement:** put the line on a new line directly AFTER the anchor, with the anchor's indentation.
- **H6 and H8:** the line becomes the first statement inside the named method's body, directly after its opening `{`.
- **Anchors:** each anchor was unique in the main tree on 2026-12-13 (`grep -c` = 1). Line numbers move while the writer works, so place by anchor.

| # | File (method) | Anchor | Line to insert |
|---|---|---|---|
| H1 | src/Reimagined.Runs/JobData.cs (LoadManifest) | `manifest.Files.Skip(1).Select(file => Path.Combine(jobsDirectory, file)).ToArray());` | `RoleActionCatalog.Extend(catalog, jobsDirectory);   // E27 data-role-actions (OF_ROLE_ACTIONS=0 = off)` |
| H2 | src/Reimagined.Combat/Casting.cs (UseUtility) | `if (UseRole(actor, ability, targetId) is { } role) return role;` | `if (UseRoleAction(actor, ability, targetId) is { } roleAction) return roleAction;   // E27 role actions` |
| H3 | src/Reimagined.Combat/CombatWorld.cs (DamageEnemy) | `var dealt = Math.Min(enemy.Health, damage);` | `RoleActionLifesteal(actor, ability, dealt, instance);   // E27 浴血` |
| H4 | src/Reimagined.Combat/Enemies.cs (UpdateEnemy hit) | `if (enemy.ReprisalUntil > Tick) incoming = (int)Math.Ceiling(incoming * ReprisalFactor);` | `incoming = RoleActionOutgoing(enemy, attack.DamageKind, incoming, Tick);   // E27 牽制` |
| H5 | src/Reimagined.Combat/Healing.cs (damage forecast) | `if(enemy.ReprisalUntil>at) damage=(int)Math.Ceiling(damage*ReprisalFactor);` | `damage = RoleActionOutgoing(enemy, attack.DamageKind, damage, at);   // E27 牽制 forecast` |
| H6 | src/Reimagined.Combat/Kit.cs, method `private bool PositionalMet(ActorState actor, EnemyState enemy, string positional)` | first line of the body | `if (RoleActionIgnoresPositionals(actor)) return true;   // E27 真北` |
| H7 | src/Reimagined.Combat/Enemies.cs (pursuit) | `var step=Math.Min(distance,enemy.Definition.PursuitSpeed/TicksPerSecond);` | `step=RoleActionPursuitStep(enemy,step);   // E27 傷腿/傷足` |
| H8 | src/Reimagined.Combat/Kit.cs, method `private void UpdateKit(ActorState actor)` | first line of the body | `RoleActionTick(actor);   // E27 速行 ends on combat` |
| H9 (optional, auto-rotation) | src/Reimagined.Combat/RoleRotation.cs (PlanRoleWeave) | `RoleUse(actor, owned.FirstOrDefault(a => IsOffGlobal(a) && Gameplay.IsHeal(a)), actor.Id, "role.second-wind", true)) return;` | `if (inCombat && PlanRoleActionWeave(actor, owned, enemy, config.Threshold("selfHealBelowFraction", 0.5))) return;   // E27 浴血/牽制` |

## 3. Which hooks are required

**H1:** nothing loads without it.

**H2:** without it, these happen:
- 牽制, 傷腿, 傷足 and 速行 fall into the generic applyStatus utility path. They are then accepted with no range, sight or in-combat check. Worse, with no target id the "target" status lands on the caster.
- 浴血, 真北, 親疏自行 (roleEffect surecast) and 雪仇 (roleEffect reprisal) still work through the existing paths.
- Treat H2 as required.

**H3-H8:** without each hook, the matching effect is accepted but does nothing:
- H3: lifesteal
- H4/H5: feint factor
- H6: true north
- H7: bind/heavy
- H8: peloton removal

## 4. Front (Program.cs)

No hook is needed. `abilityByAction` (Program.cs:322-323) is built from `catalog.Abilities`, so 7542/7549/7546/7554/7553/7557 map to the new abilities.

7548 maps to the first catalog copy, `tank.arms_length`. `CombatWorld.OwnedAlias` resolves it to the job's own copy; checked for PGL with RequestAbility.

`Confirm` → `ConfirmIntent` was checked on a RunService-built original-kit field run (test `original_kit_field_run_...`).

`Confirm` still answers `no-rule-ability` when the human is not in a field world (`fields.Present`). So the live retest must be done in a field.

## 5. Optional

`CombatWorld.Hostile` (ClientTimed.cs) lists `"addle" or "sleep" or "reprisal"`. Adding `or "feint" or "leg-graze" or "foot-graze"` makes ConfirmIntent retarget those three to another engaged enemy when the client's target is gone. Without it, a confirm whose target is gone is refused `invalid-role-target`, the same as before for any non-listed utility.

## 6. After integration

Run these:

    python tools/job_audit/check_role_actions.py
    Reimagined.RoleActions.Checks <root>
    JobSim roles <root> --update
    JobSim starters <root> --update

The two golden updates are expected: MRD/WAR now weave 雪仇. See STATUS.md.
