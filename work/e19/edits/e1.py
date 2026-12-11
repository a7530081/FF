from ed import rep
R='D:/Download/remake/src/'
# FieldWorld: strand recovery + replay check
p=R+'Reimagined.Server/FieldWorld.cs'
rep(p,"""        public double Facing;
        public bool Fighting;
    }
""","""        public double Facing;
        public bool Fighting;
        public long StrandedSince = -1;     // E19 companion-strand-recover-v1
    }
""")
rep(p,"""                    var at = ToWorld(position);
                    var spot = FormationPoint(s, companion, at, foe.At);""","""                    var at = ToWorld(position);
                    // E19 (rule companion-strand-recover-v1, implementation_choice; work/e19/re-s152 analysis of e18-s152a/b/c): a fighting
                    // companion whose height differs from the player's by more than StrandHeight m (a lower collision layer the straight
                    // SetMoveInput walk dropped it onto, x~171 y~-40 in 152) or that is more than StrandPlanar m away for StrandSeconds is
                    // placed back at its follow slot. Before, it stood within auto reach but without line of sight: autos only, no skills.
                    var stranded = Math.Abs(at.Y - s.Feet.Y) > StrandHeight || Planar(at, s.Feet) > StrandPlanar;
                    if (!stranded) companion.StrandedSince = -1;
                    else if (companion.StrandedSince < 0) companion.StrandedSince = tick;
                    else if (tick - companion.StrandedSince >= (long)(StrandSeconds * CombatWorld.TicksPerSecond) && FollowPoint(s, companion.Slot, true) is { } back)
                    {
                        w.PlaceActor(companion.Id, ToCombat(back));
                        Console.WriteLine($"TIMELINE companion-recover {companion.Id} {companion.JobId} from ({at.X:F1},{at.Y:F1},{at.Z:F1}) to ({back.X:F1},{back.Y:F1},{back.Z:F1}) player y {s.Feet.Y:F1} tick={tick}");
                        companion.StrandedSince = -1;
                        StrandRecoveries++;
                        continue;
                    }
                    var spot = FormationPoint(s, companion, at, foe.At);""")
rep(p,"""    internal bool CompanionFormation { get; set; }
""","""    internal bool CompanionFormation { get; set; }
    public const float StrandHeight = 4f, StrandPlanar = 35f; public const double StrandSeconds = 1.5;
    public int StrandRecoveries { get; private set; }
""")
rep(p,"""                        if (attempt > 0) Console.WriteLine($"COMPANION {id} field run id reused in the save; entered with attempt {attempt}");
                        break;""","""                        // E19 (work/e19/re-s152): a second recruit in the same session reused the attempt-1 id; the store replayed that
                        // receipt and handed back the run that had already ended at the first dismissal (no drafts/EXP afterwards). An entry
                        // whose run is not active is taken as a replay and the next attempt id is used.
                        if (profile.Run is not { Phase: RunPhase.Active } && attempt < 16)
                        { Console.WriteLine($"COMPANION {id} attempt {attempt} replayed an ended run; trying the next id"); continue; }
                        if (attempt > 0) Console.WriteLine($"COMPANION {id} field run id reused in the save; entered with attempt {attempt}");
                        break;""")
# overkill guard v3
rep(R+'Reimagined.Combat/State.cs',"    public int LastHitDamage { get; set; }","    public int LastHitDamage { get; set; }\n    public long LastHitAt { get; set; } = -1;          // E19 elemental-overkill-guard-v3\n    public long OverkillHeldSince { get; set; } = -1;   // E19 elemental-overkill-guard-v3")
rep(R+'Reimagined.Combat/TimeToKill.cs',"        actor.LastHitDamage = dealt;\n","        actor.LastHitDamage = dealt;\n        actor.LastHitAt = Tick;\n")
p=R+'Reimagined.Combat/ElementalRotation.cs'
rep(p,"        var others = actors.Values.Where(a => a != actor && a.Health > 0 && a.TargetId == enemy.Definition.Id).Sum(a => (long)a.LastHitDamage);",
"""        // E19 (elemental-overkill-guard-v3, client-timed actors only): only allies that actually hit within the last
        // OverkillRecentHitSeconds count (e18-s152c 488-502: stale LastHitDamage of a BRD/WHM that had stopped hitting held 14 s)
        var others = actors.Values.Where(a => a != actor && a.Health > 0 && a.TargetId == enemy.Definition.Id &&
                (!actor.ClientTimed || a.LastHitAt >= Tick - Seconds(OverkillRecentHitSeconds))).Sum(a => (long)a.LastHitDamage);""")
rep(p,"""                if (other is null) return false;
                aim = other;
            }""","""                if (other is null)
                {
                    // E19 (elemental-overkill-guard-v3, client-timed actors only, implementation_choice): the guard holds at most
                    // OverkillHoldSeconds; then the hardcast goes out anyway (a target that dies mid-cast retargets or fizzles without a
                    // visible interruption, client-cast-retarget-v1). Before, the hold had no end: e18-s152c 13-14 s GCD stalls.
                    if (!actor.ClientTimed) return false;
                    if (actor.OverkillHeldSince < 0 || Tick - actor.OverkillHeldSince > Seconds(3)) actor.OverkillHeldSince = Tick;
                    if (Tick - actor.OverkillHeldSince < Seconds(OverkillHoldSeconds)) return false;
                }
                else aim = other;
            }""")
rep(p,"""            if (!BeginAbility(actor, ability, aim.Definition.Id, null, false, ctx.NeedsMobileCast ? PrepareMobileHardcast : null).Accepted) return false;""",
"""            if (!BeginAbility(actor, ability, aim.Definition.Id, null, false, ctx.NeedsMobileCast ? PrepareMobileHardcast : null).Accepted) return false;
            actor.OverkillHeldSince = -1;""")
rep(p,"    private bool OverkillLikely(","    public const double OverkillHoldSeconds = 1.0, OverkillRecentHitSeconds = 3.0;\n    private bool OverkillLikely(")
# auto attack hold
p=R+'Reimagined.Combat/AutoAttack.cs'
old="        if (actor.Cast is not null || Tick < actor.NextAutoAttackAt) return;\n"
rep(p,old,old+"""        // E19 (rule client-melee-first-v1, client-timed actors only, implementation_choice): while the client's own weaponskill for
        // this target is queued (intent younger than AutoAttackIntentHoldSeconds) the swing waits. e18-gla: every Fast Blade intent
        // lost its Lv1-3 target to a 90-potency swing 0.23 s later (67 target-gone expiries, 2 Fast Blades in 209 s).
        if (actor.ClientTimed && actor.Intent is { } held && held.TargetId == target.Definition.Id && Tick - held.DecidedAt < Seconds(AutoAttackIntentHoldSeconds)) return;
""")
rep(p,"    public const double AutoAttackSeconds = 3.0,","    public const double AutoAttackIntentHoldSeconds = 1.5;\n    public const double AutoAttackSeconds = 3.0,")
# Program melee approach
p=R+'Reimagined.OriginalFront/Program.cs'
rep(p,"""    private void RoamStep()
    {
        if (!a.Roam) return;""","""    private void RoamStep()
    {
        if (!a.Roam)
        {
            // E19 (original-front-melee-close-v1, implementation_choice): a melee player closes in on its engaged monster in a fight
            // without --roam too (e18-gla: Approach was only reached with --roam, the GLA never moved and the client printed
            // the out-of-range message). Ranged jobs keep the E10 rule (approach only with --roam).
            if (!ManualPaused && Auto && clientReady && fields.Present(CharacterId) && fields.InCombat(CharacterId) && !playerDown && PlayerRange().Melee) Approach();
            else if (roam is { Id: "approach" }) StopRoam("fight over");
            return;
        }""")
rep(p,"""        var me = snap.Actors.FirstOrDefault(x => x.Id == CharacterId);
        if (me is null || me.Cast is not null || w.PendingIntent(CharacterId) is not null)""","""        var me = snap.Actors.FirstOrDefault(x => x.Id == CharacterId);
        // E19 (original-front-melee-close-v1): a melee intent whose target is out of the client's reach is dropped (not a client refusal)
        // so the player walks in instead of waiting for a request the client never sends (e18-gla line 868 early return)
        if (me is not null && me.Cast is null && w.PendingIntent(CharacterId) is { } pend && PlayerRange().Melee && pend.TargetId is { } pt &&
            snap.Enemies.FirstOrDefault(e => e.Id == pt) is { } pe && D(pe.Position.X, pe.Position.Z) > MeleeReach + 0.5)
        {
            w.DropIntent(CharacterId, pend.Id, "out-of-reach");
            Console.WriteLine($"TIMELINE melee-intent-dropped {pend.Id} target {pt} at {D(pe.Position.X, pe.Position.Z):F1} m tick={tick} hostT={Now():F3}");
        }
        if (me is null || me.Cast is not null || w.PendingIntent(CharacterId) is not null)""")
print('e1 ok')
