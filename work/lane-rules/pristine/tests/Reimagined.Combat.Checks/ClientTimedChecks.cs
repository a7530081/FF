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
            // rangeMeters 25 for THM spells: margin min(1.5, 10%) -> intents only within 23.5 m; a server-timed actor still casts at 24 m
            var far = World(24.0, true);
            Require(NextIntent(far, 300) is null, "no client-timed intent at 24.0 m");
            var near = World(23.0, true);
            Require(NextIntent(near, 300) is not null, "a client-timed intent at 23.0 m");
            var server = World(24.0, false);
            server.Advance(300);
            Require(server.Snapshot().Events.Any(e => e.Kind == "cast-started" && e.ActorId == "main"), "a server-timed actor casts at 24.0 m");
        });
    }

    private static bool ClientTimedReason(string reason) => CombatWorld.IsClientRefusalReason(reason);
}
