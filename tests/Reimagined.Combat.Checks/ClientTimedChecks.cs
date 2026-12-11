using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// E9 (docs/original-client-play.md E9 item 1): client-timed intents must not loop on an action the unmodified client refuses.
/// Headless engineering checks of rules client-refusal-lockout-v1 and client-range-margin-v1 (implementation_choice), not client
/// evidence.
/// </summary>
internal static class ClientTimedChecks
{
    public static void Register(SkillCatalog catalog, Action<string, Action> check)
    {
        void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
        RunState Thm(int level, params string[] selected)
        {
            var state = new RunState { Id = "ct-run", CharacterId = "ct", JobId = "THM", BuildId = "thm.foundation", PermanentLevelAtEntry = level,
                AbilityQuestsAtEntry = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet() };
            foreach (var a in catalog.Abilities.Where(a => a.Category == AbilityCategory.Innate && a.MinPermanentLevel <= level && a.JobIds.Contains("THM")))
                state.Abilities[a.Id] = 1;
            foreach (var id in selected) state.Abilities[id] = 1;
            return state;
        }
        CombatWorld World(double distance, bool clientTimed)
        {
            var encounter = new EncounterDefinition("ct-encounter", "Client-timed validation",
                [new EnemyDefinition("dummy", "Client-timed dummy", new CombatPoint(0, distance), 10_000_000, true, 30, Attacks: [])]);
            var world = new CombatWorld(catalog, encounter);
            world.AddActor("main", Thm(10, "thm.blizzard", "thm.fire"), new CombatPoint(0, 0));
            if (clientTimed) world.SetClientTimed("main", true);
            return world;
        }
        (string Id, string Ability)? NextIntent(CombatWorld world, int maxTicks)
        {
            for (var i = 0; i < maxTicks; i++)
            {
                if (world.PendingIntent("main") is { } p) return (p.Id, p.AbilityId);
                world.Advance();
            }
            return null;
        }

        check("client_timed_intent_locks_out_an_action_the_client_refuses_twice_and_offers_the_next_legal_one", () =>
        {
            var world = World(8, true);
            var first = NextIntent(world, 600) ?? throw new InvalidOperationException("no intent at 8 m");
            world.DropIntent("main", first.Id, "client:no-request-1.6s");
            Require(world.ClientRefusalState("main", first.Ability).Count == 1, "one refusal counted");
            var second = NextIntent(world, 120) ?? throw new InvalidOperationException("no second intent");
            Require(second.Ability == first.Ability, $"the first refusal alone does not lock out ({second.Ability} after {first.Ability})");
            world.DropIntent("main", second.Id, "client:no-request-1.6s");
            var events = world.Snapshot().Events;
            Require(events.Any(e => e.Kind == "client-refused" && e.AbilityId == first.Ability && e.Amount == CombatWorld.ClientRefusalLimit),
                "client-refused emitted at the limit");
            Require(world.ClientRefusalState("main", first.Ability).BlockedSeconds > CombatWorld.ClientRefusalBlockSeconds - 0.1, "lockout running");
            var third = NextIntent(world, 120) ?? throw new InvalidOperationException("no intent after the lockout: the planner did not fall through");
            Require(third.Ability != first.Ability, $"a different action is offered during the lockout ({third.Ability})");
            var (result, _) = world.ConfirmIntent("main", third.Ability, null);
            Require(result.Accepted, "the other action is accepted: " + result.Reason);
            // a confirmed request clears that ability's count; a target-gone drop is not a refusal
            Require(ClientTimedReason("client:stale") == false && ClientTimedReason("client:no-request-1.6s") && ClientTimedReason("timeout"),
                "refusal reasons");
        });

        check("client_timed_intent_keeps_a_range_margin_the_client_needs_for_an_approaching_target", () =>
        {
            // rangeMeters 25 for THM spells: margin min(2.5, 10%) (client-range-margin-v2) -> intents only within 22.5 m; a server-timed actor still casts at 24 m
            var far = World(24.0, true);
            Require(NextIntent(far, 300) is null, "no client-timed intent at 24.0 m");
            var near = World(22.0, true);
            Require(NextIntent(near, 300) is not null, "a client-timed intent at 22.0 m");
            var server = World(24.0, false);
            server.Advance(300);
            Require(server.Snapshot().Events.Any(e => e.Kind == "cast-started" && e.ActorId == "main"), "a server-timed actor casts at 24.0 m");
        });

        // E10 (client-confirm-retarget-v1 / client-cast-retarget-v1): a target that dies between the intent and the client's request,
        // or during the client's own cast, never cancels the player's cast (no ACS 700): retarget to a living enemy, else fizzle.
        check("client_timed_request_for_a_dead_target_retargets_or_fizzles_instead_of_refusing", () =>
        {
            var world = World(8, true);
            var intent = NextIntent(world, 600) ?? throw new InvalidOperationException("no intent");
            Require(world.RemoveEnemy("dummy", "defeated"), "enemy removed");
            var (result, _) = world.ConfirmIntent("main", intent.Ability, "dummy");
            Require(result.Accepted && result.Reason == "fizzled", "request accepted and fizzled: " + result.Reason);
            var events = world.Snapshot().Events;
            Require(events.Any(e => e.Kind == "confirm-fizzled"), "confirm-fizzled emitted");
            Require(!events.Any(e => e.Kind == "cast-cancelled"), "no cast-cancelled");

            var two = World(8, true);
            two.AddEnemy(new EnemyDefinition("second", "Client-timed second", new CombatPoint(2, 8), 10_000_000, true, 30, Attacks: []), "main");
            var i2 = NextIntent(two, 600) ?? throw new InvalidOperationException("no intent (two enemies)");
            var (r2, _) = two.ConfirmIntent("main", i2.Ability, two.PendingIntent("main")?.TargetId);
            Require(r2.Accepted, "confirm accepted: " + r2.Reason);
            var started = two.Snapshot().Events.LastOrDefault(e => e.Kind == "cast-started" && e.ActorId == "main")
                ?? throw new InvalidOperationException("no cast started after the confirm");
            Require(two.RemoveEnemy(started.TargetId!, "defeated"), "cast target removed");
            two.Advance(240);
            var ev = two.Snapshot().Events;
            Require(!ev.Any(e => e.Kind == "cast-cancelled" && e.ActorId == "main"), "a cast whose target died is not cancelled");
            Require(ev.Any(e => e.Kind is "cast-retargeted" or "cast-fizzled" && e.ActorId == "main"),
                "retargeted or fizzled: " + string.Join(",", ev.Where(e => e.ActorId == "main").Select(e => e.Kind).Distinct()));
        });

        // E11 (original-front-manual-move-v1): the human walking in its own client wins: the position is taken, a running hard cast
        // is interrupted ("movement"), an outstanding hard-cast intent is dropped without a refusal, no hard-cast intent is offered
        // while walking, and auto-casting resumes after the player stops.
        check("client_timed_manual_walk_interrupts_the_cast_holds_hardcast_intents_and_resumes_after_stopping", () =>
        {
            var world = World(8, true);
            var intent = NextIntent(world, 600) ?? throw new InvalidOperationException("no intent");
            // an outstanding hard-cast intent is dropped by a walk, not counted as a client refusal
            world.NoteClientWalk("main", new CombatPoint(0.4, 0), 1.0);
            Require(world.PendingIntent("main") is null, "intent dropped by the walk");
            Require(world.Snapshot().Events.Any(e => e.Kind == "cast-intent-expired" && e.Detail == "client-walking"), "client-walking expiry emitted");
            Require(world.ClientRefusalState("main", intent.Ability).Count == 0, "a walk is not a client refusal");
            // walking for 2 s (reports every 6 ticks): no hard-cast intent, position follows the client
            for (var i = 0; i < 20; i++)
            {
                world.NoteClientWalk("main", new CombatPoint(0.4 + i * 0.5, 0), 1.0);
                world.Advance(6);
                Require(world.PendingIntent("main") is null, $"no intent while walking (report {i})");
            }
            Require(world.IsClientWalking("main"), "walking state held between reports");
            // stop: auto-casting resumes after the hold
            var resumed = NextIntent(world, 300) ?? throw new InvalidOperationException("no intent after the player stopped");
            Require(!world.IsClientWalking("main"), "walking ended");
            var (result, _) = world.ConfirmIntent("main", resumed.Ability, null);
            Require(result.Accepted, "resumed cast accepted: " + result.Reason);
            // a walk during the running hard cast interrupts it as in the original
            world.Advance(10);
            world.NoteClientWalk("main", new CombatPoint(10.0, 0.5), 1.0);
            var ev = world.Snapshot().Events;
            Require(ev.Any(e => e.Kind == "cast-cancelled" && e.ActorId == "main" && e.Detail == "movement"),
                "cast cancelled with reason movement: " + string.Join(",", ev.Where(e => e.ActorId == "main").Select(e => e.Kind + ":" + e.Detail).TakeLast(5)));
            // inert for a server-timed actor: nothing calls NoteClientWalk there, and the walking flag is per actor
            var server = World(8, false);
            Require(!server.IsClientWalking("main"), "server-timed actor not walking");
        });
    }

    private static bool ClientTimedReason(string reason) => CombatWorld.IsClientRefusalReason(reason);
}
