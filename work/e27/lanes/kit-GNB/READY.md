# kit-GNB READY

Verdict: READY for integration, engineering level only (no client or human play evidence). kit-GNB.patch applies with `git apply --check` from the repo root; the checker passed 76/76 on a scratch copy with hooks H1-H4.
Switch: add the catalog line (HOOKS.md D1/D2); the C# hooks H1-H4 are inert for every other job (new data keys only). Without H1-H4 the kit loads but follow-up statuses ignore their level, ready statuses are consumed by their own granter, Superbolide keeps full HP, and 彈道 is rejected; the checker then fails visibly.
Unblocks: GNB as a playable and AI-companion tank (tank-v1 ladder + spec rotation) Lv1-100 incl. 續劍 quest gating (68802); template (generator + checker) for the remaining tank/role kits.
Conflicts: shares Kit.cs/Casting.cs/ActorStatusEffects.cs hook sites with any lane adding hooks near them (line-local one-liners, no overlap with rotation-PGL's hooks known); jobs.catalog manifest line is a shared edit; new status keys fromLevel/survivesSameAction/healthCapFraction/internal must not be reused with other meanings. GNB add to the catalog needs job-promotions/job-quests rows already present (68797).
