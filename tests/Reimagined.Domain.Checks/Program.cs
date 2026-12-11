using System.Text.Json;
using Reimagined.Domain;

var results = new List<object>();
int failures = 0;
Check("mana_reservation_precommit_cancel_and_idempotent_retry", () =>
{
    var world = TestWorld(Job.WhiteMage, 100, 20);
    var command = new Command("heal-one", "player", "whm.heal", "friend");
    var accepted = world.Submit("human", command);
    Equal(true, accepted.Accepted);
    Equal(100, world.GetActor("player").Mana);
    Equal(20, world.GetActor("player").ReservedMana);
    Equal(accepted, world.Submit("human", command));
    Equal("command_id_conflict", world.Submit("human", command with { Ability = "whm.rescue" }).Reason);
    world.Advance(17);
    Equal(true, world.Submit("human", new("cancel", "player", "action.cancel")).Accepted);
    world.Advance(60);
    Equal(100, world.GetActor("player").Mana);
    Equal(0, world.GetActor("player").ReservedMana);
    Equal(20, world.GetActor("friend").Health);
    Equal(accepted, world.Submit("human", command));
    Equal(null, world.GetActor("player").Action);
});

Check("postcommit_cancel_keeps_cost_and_prevents_heal", () =>
{
    var world = TestWorld(Job.WhiteMage, 100, 20);
    world.Submit("human", new("heal", "player", "whm.heal", "friend"));
    world.Advance(18);
    Equal(80, world.GetActor("player").Mana);
    Equal(0, world.GetActor("player").ReservedMana);
    world.Submit("human", new("cancel", "player", "action.cancel"));
    world.Advance(60);
    Equal(20, world.GetActor("friend").Health);
    Equal(80, world.GetActor("player").Mana);
});

Check("heal_impact_occurs_once_through_snapshot_retry", () =>
{
    var world = TestWorld(Job.WhiteMage, 100, 20);
    var command = new Command("heal", "player", "whm.heal", "friend");
    world.Submit("human", command);
    world.Advance(29);
    var restored = World.Restore(world.Snapshot());
    Equal(true, restored.Submit("human", command).Accepted);
    restored.Advance(100);
    Equal(45, restored.GetActor("friend").Health);
    Equal(80, restored.GetActor("player").Mana);
    Equal(1, restored.Events.Count(e => e.Kind == "healed"));
});

Check("hit_ids_prevent_duplicate_damage_and_survive_restore", () =>
{
    var world = TestWorld(Job.Paladin);
    var hit = new Attack("enemy-swing", 0, "enemy", "player", 17);
    Equal(17, world.ApplyAttack(hit).Damage);
    Equal("duplicate_hit", world.ApplyAttack(hit).Reason);
    var restored = World.Restore(world.Snapshot());
    Equal("duplicate_hit", restored.ApplyAttack(hit).Reason);
    Equal(83, restored.GetActor("player").Health);
});

Check("guard_facing_precise_window_and_target_bound_counter", () =>
{
    var world = TestWorld(Job.Paladin);
    world.AddActor(new("other", "enemy", 2, Job.Enemy, new(1000, 1000)));
    world.Submit("human", new("guard", "player", "pld.guard_start"));
    Equal(true, world.ApplyAttack(new("front", 0, "enemy", "player", 20)).Blocked);
    Equal(92, world.GetActor("player").Health);
    Equal(82, world.GetActor("player").Stamina);
    Equal("enemy", world.GetActor("player").CounterTarget);
    Equal("counter_opportunity_missing", world.Submit("human", new("wrong-counter", "player", "pld.counter", "other")).Reason);
    Equal(true, world.Submit("human", new("counter", "player", "pld.counter", "enemy")).Accepted);
    world.Advance(18);
    Equal(90, world.GetActor("enemy").Health);
    Equal(15, world.GetActor("enemy").Stagger);
    world.Advance(12);
    Equal("counter_opportunity_missing", world.Submit("human", new("second-counter", "player", "pld.counter", "enemy")).Reason);
    world.Submit("human", new("face-away", "player", "actor.face", Destination: new(-1000, 0)));
    world.Submit("human", new("guard-away", "player", "pld.guard_start"));
    Equal(false, world.ApplyAttack(new("back", 0, "enemy", "player", 20)).Blocked);
});

Check("guard_repeated_start_does_not_refresh_precise_window", () =>
{
    var world = TestWorld(Job.Paladin);
    world.Submit("human", new("guard", "player", "pld.guard_start"));
    world.Advance(12);
    world.Submit("human", new("guard-again", "player", "pld.guard_start"));
    Equal(true, world.ApplyAttack(new("swing", 0, "enemy", "player", 10)).Blocked);
    Equal(null, world.GetActor("player").CounterTarget);
});

Check("guard_exhaustion_is_nonnegative_and_cannot_restart_early", () =>
{
    var world = TestWorld(Job.Paladin, stamina: 5);
    world.Submit("human", new("guard", "player", "pld.guard_start"));
    Equal(false, world.ApplyAttack(new("heavy", 0, "enemy", "player", 20)).Blocked);
    Equal(0, world.GetActor("player").Stamina);
    Equal(60L, world.GetActor("player").GuardBrokenUntil);
    Equal("guard_unavailable", world.Submit("human", new("too-soon", "player", "pld.guard_start")).Reason);
    world.Advance(69);
    Equal(1, world.GetActor("player").Stamina);
    Equal(true, world.Submit("human", new("recovered", "player", "pld.guard_start")).Accepted);
});

Check("aerial_state_ground_avoidance_budget_and_landing", () =>
{
    var world = TestWorld(Job.Dragoon);
    world.Submit("human", new("jump", "player", "drg.jump"));
    world.Advance(6);
    Equal(true, world.GetActor("player").Airborne);
    Equal("evaded_airborne", world.ApplyAttack(new("floor", 0, "enemy", "player", 20, AttackKind.Ground)).Reason);
    Equal(true, world.ApplyAttack(new("vertical", 0, "enemy", "player", 10, AttackKind.Vertical)).Applied);
    Equal(true, world.Submit("human", new("shift1", "player", "drg.air_shift", Destination: new(1000, 0))).Accepted);
    Equal(true, world.Submit("human", new("shift2", "player", "drg.air_shift", Destination: new(2000, 0))).Accepted);
    Equal("air_budget_exhausted", world.Submit("human", new("shift3", "player", "drg.air_shift", Destination: new(2500, 0))).Reason);
    world.Submit("human", new("dive", "player", "drg.dive", Destination: new(1000, 0)));
    world.Advance(30);
    Equal(false, world.GetActor("player").Airborne);
    Equal(82, world.GetActor("enemy").Health);
    world.Advance(59);
    Equal(0, world.GetActor("player").AirBudget);
    world.Advance(1);
    Equal(2, world.GetActor("player").AirBudget);
});

Check("black_mage_heat_and_stabilization_without_forced_element_loop", () =>
{
    var world = TestWorld(Job.BlackMage);
    for (int i = 0; i < 3; i++)
    {
        Equal(true, world.Submit("human", new("fire" + i, "player", "blm.fire", Destination: new(1000, 0))).Accepted);
        world.Advance(60);
    }
    Equal(75, world.GetActor("player").Heat);
    Equal(25, world.GetActor("player").Mana);
    Equal("element_unstable", world.Submit("human", new("unstable", "player", "blm.fire")).Reason);
    world.Submit("human", new("stabilize", "player", "blm.stabilize"));
    world.Advance(59);
    Equal(25, world.GetActor("player").Mana);
    world.Submit("human", new("cancel", "player", "action.cancel"));
    Equal(75, world.GetActor("player").Heat);
    world.Submit("human", new("stabilize2", "player", "blm.stabilize"));
    world.Advance(60);
    Equal(45, world.GetActor("player").Mana);
    Equal(50, world.GetActor("player").Heat);
    Equal(true, world.Submit("human", new("fire-again", "player", "blm.fire")).Accepted);
});

Check("protection_fields_nonstacking_expiry_and_anchor_recovery", () =>
{
    var world = TestWorld(Job.WhiteMage);
    var first = new Command("protect1", "player", "whm.protect", Destination: default(Point));
    world.Submit("human", first);
    Equal(1, world.GetActor("player").Anchors);
    world.Advance(30);
    world.Submit("human", new("protect2", "player", "whm.protect", Destination: default(Point)));
    world.Advance(30);
    Equal(2, world.GetActor("player").Anchors);
    Equal("anchor_limit", world.Submit("human", new("protect3", "player", "whm.protect")).Reason);
    Equal(14, world.ApplyAttack(new("strike", 0, "enemy", "player", 20)).Damage);
    Equal(true, world.Submit("human", first).Accepted);
    Equal(2, world.Fields.Count);
    world.Advance(258);
    Equal(1, world.GetActor("player").Anchors);
    world.Advance(30);
    Equal(0, world.GetActor("player").Anchors);
    Equal(20, world.ApplyAttack(new("strike2", 0, "enemy", "player", 20)).Damage);
    Equal(true, world.Submit("human", new("protect4", "player", "whm.protect")).Accepted);
});

Check("rescue_target_exclusive_reservation_cancel_and_retry", () =>
{
    var world = TestWorld(Job.WhiteMage, friendHealth: 0);
    world.AddActor(new("second", "p2", 1, Job.WhiteMage, new(1000, 1000)));
    world.AddSession("human2", "p2", "second");
    world.Submit("human", new("rescue1", "player", "whm.rescue", "friend"));
    Equal("target_reserved", world.Submit("human2", new("rescue2", "second", "whm.rescue", "friend")).Reason);
    Equal(100, world.GetActor("second").Mana);
    world.Submit("human", new("cancel", "player", "action.cancel"));
    Equal(true, world.Submit("human2", new("rescue3", "second", "whm.rescue", "friend")).Accepted);
    world.Advance(90);
    Equal(25, world.GetActor("friend").Health);
    Equal(65, world.GetActor("second").Mana);
    Equal(1, world.Events.Count(e => e.Kind == "rescued"));
});

Check("ownership_and_offline_switch_keep_single_controller", () =>
{
    var world = TestWorld(Job.Paladin);
    Equal("ownership_denied", world.Submit("stranger", new("intrude", "player", "pld.guard_start")).Reason);
    Equal("ownership_denied", world.Submit("human", new("intrude2", "enemy", "pld.guard_start")).Reason);
    Equal("reserved_session", world.Submit("$ai", new("spoof", "friend", "whm.heal", "player")).Reason);
    var switchCommand = new Command("switch", "player", "session.switch", "friend");
    var switchResult = world.Submit("human", switchCommand);
    Equal(true, switchResult.Accepted);
    Equal(switchResult, world.Submit("human", switchCommand));
    Equal(true, world.GetActor("player").AutoPilot);
    Equal(false, world.GetActor("friend").AutoPilot);
    Equal("ownership_denied", world.Submit("human", new("old-control", "player", "pld.guard_start")).Reason);
    var multiplayer = TestWorld(Job.Paladin, mode: WorldMode.Multiplayer);
    Equal("switch_requires_offline_session", multiplayer.Submit("human", new("switch", "player", "session.switch", "friend")).Reason);
});

Check("ai_uses_same_guard_heal_and_counter_command_path", () =>
{
    var world = TestWorld(Job.Dragoon, health: 40);
    world.AddActor(new("guard", "party", 1, Job.Paladin, default, AutoPilot: true));
    world.AddActor(new("healer", "party", 1, Job.WhiteMage, new(0, 1000), AutoPilot: true));
    world.RunAi();
    Equal(true, world.GetActor("guard").Guarding);
    Equal(20, world.GetActor("healer").ReservedMana);
    world.ApplyAttack(new("hit-guard", 0, "enemy", "guard", 10));
    world.Advance(1, runAi: true);
    Equal("pld.counter", world.GetActor("guard").Action);
    world.Advance(30, runAi: true);
    Equal(65, world.GetActor("player").Health);
    Equal(90, world.GetActor("enemy").Health);
    Equal(1, world.Events.Count(e => e.Kind == "healed"));
});

Check("snapshot_continuation_is_byte_deterministic", () =>
{
    var world = TestWorld(Job.WhiteMage, friendHealth: 0);
    world.Submit("human", new("rescue", "player", "whm.rescue", "friend"));
    world.Advance(61);
    var restored = World.Restore(world.Snapshot());
    world.Advance(100, runAi: true);
    restored.Advance(100, runAi: true);
    Equal(world.Snapshot(), restored.Snapshot());
    Equal(25, restored.GetActor("friend").Health);
    var corrupted = world.Snapshot().Replace("\"Mana\":65", "\"Mana\":-1", StringComparison.Ordinal);
    Throws<InvalidDataException>(() => World.Restore(corrupted));
});

Check("ice_heavy_interaction_changes_armor_once", () =>
{
    var world = TestWorld(Job.BlackMage);
    world.Submit("human", new("ice", "player", "blm.ice", "enemy"));
    world.Advance(30);
    var hit = new Attack("impact", 0, "friend", "enemy", 10, AttackKind.Heavy);
    world.ApplyAttack(hit);
    Equal(80, world.GetActor("enemy").Armor);
    world.ApplyAttack(hit);
    Equal(80, world.GetActor("enemy").Armor);
});

Check("water_conduction_has_spatial_connectivity_and_single_hit", () =>
{
    var world = TestWorld(Job.BlackMage);
    world.AddActor(new("wet", "enemy", 2, Job.Enemy, new(4000, 0)));
    world.AddActor(new("dry", "enemy", 2, Job.Enemy, new(4000, 5000)));
    world.AddWater("water-a", new(1500, 0), 2000, 300);
    world.AddWater("water-b", new(4000, 0), 2000, 300);
    world.Submit("human", new("thunder", "player", "blm.thunder", "enemy"));
    world.Advance(100);
    Equal(88, world.GetActor("enemy").Health);
    Equal(92, world.GetActor("wet").Health);
    Equal(100, world.GetActor("dry").Health);
});

Check("downing_interrupts_cast_and_releases_uncommitted_cost", () =>
{
    var world = TestWorld(Job.WhiteMage, health: 10, friendHealth: 0);
    world.Submit("human", new("rescue", "player", "whm.rescue", "friend"));
    Equal(35, world.GetActor("player").ReservedMana);
    world.ApplyAttack(new("fatal", 0, "enemy", "player", 10));
    Equal(0, world.GetActor("player").ReservedMana);
    Equal(100, world.GetActor("player").Mana);
    Equal(null, world.GetActor("player").Action);
    world.AddActor(new("replacement", "p2", 1, Job.WhiteMage, new(0, 1000)));
    world.AddSession("human2", "p2", "replacement");
    Equal(true, world.Submit("human2", new("rescue2", "replacement", "whm.rescue", "friend")).Accepted);
});

Check("counter_cancel_cannot_duplicate_reserved_opportunity", () =>
{
    var world = TestWorld(Job.Paladin);
    world.Submit("human", new("guard", "player", "pld.guard_start"));
    world.ApplyAttack(new("swing", 0, "enemy", "player", 10));
    world.Submit("human", new("counter", "player", "pld.counter", "enemy"));
    world.Submit("human", new("cancel", "player", "action.cancel"));
    Equal("counter_opportunity_missing", world.Submit("human", new("counter2", "player", "pld.counter", "enemy")).Reason);
    world.Advance(60);
    Equal(100, world.GetActor("enemy").Health);
});

Check("checkpoint_atomic_replace_restores_inflight_and_receipts", () =>
{
    string directory = Path.Combine(Path.GetTempPath(), "reimagined-check-" + Guid.NewGuid().ToString("N"));
    string file = Path.Combine(directory, "world.json");
    try
    {
        var world = TestWorld(Job.WhiteMage, friendHealth: 20);
        world.SaveCheckpoint(file);
        var command = new Command("heal", "player", "whm.heal", "friend");
        world.Submit("human", command);
        world.Advance(20);
        world.SaveCheckpoint(file);
        var restored = World.LoadCheckpoint(file);
        Equal(world.Snapshot(), restored.Snapshot());
        Equal(true, restored.Submit("human", command).Accepted);
        restored.Advance(20);
        Equal(45, restored.GetActor("friend").Health);
        Equal(1, Directory.GetFiles(directory).Length);
    }
    finally
    {
        if (File.Exists(file)) File.Delete(file);
        if (Directory.Exists(directory)) Directory.Delete(directory);
    }
});

string evidence = args.Length > 0 ? args[0] : "domain-checks.json";
Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(evidence))!);
File.WriteAllText(evidence, JsonSerializer.Serialize(new
{
    schemaVersion = 1, executedAtUtc = DateTimeOffset.UtcNow, runtime = Environment.Version.ToString(),
    scope = "Renderer-independent engineering rules checks. No visual, animation, balance or human-play quality acceptance.",
    passed = results.Count - failures, failed = failures, checks = results
}, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"Domain checks: {results.Count - failures} passed, {failures} failed.");
return failures == 0 ? 0 : 1;

void Check(string name, Action action)
{
    try { action(); results.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
    catch (Exception error) { failures++; results.Add(new { name, passed = false, error = error.ToString() }); Console.WriteLine("FAIL " + name + ": " + error.Message); }
}

static void Equal<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual))
        throw new InvalidOperationException($"Expected {expected}, got {actual}.");
}

static void Throws<T>(Action action) where T : Exception
{
    try { action(); }
    catch (T) { return; }
    throw new InvalidOperationException("Expected exception " + typeof(T).Name);
}

static World TestWorld(Job job, int health = 100, int friendHealth = 100, int stamina = 100, WorldMode mode = WorldMode.Offline)
{
    var world = new World(mode);
    world.AddActor(new("player", "party", 1, job, default, Health: health, Stamina: stamina));
    world.AddActor(new("friend", "party", 1, Job.Dragoon, new(1000, 0), Health: friendHealth, AutoPilot: true));
    world.AddActor(new("enemy", "enemy", 2, Job.Enemy, new(1000, 0)));
    world.AddSession("human", "party", "player");
    return world;
}
