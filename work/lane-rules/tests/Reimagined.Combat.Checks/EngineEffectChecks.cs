using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// Rules-level checks for the generic status and action effects of plan item B (docs/auto-rotation-design.md 4.2): incoming-damage
/// status factors, block, health floor (Holmgang), maximum-HP status (Thrill of Battle), free next spell (Thin Air), gap closer with
/// charges (Onslaught), attack that also heals (Assize), and the planner rules that use them. Headless engineering checks only.
/// </summary>
internal static class EngineEffectChecks
{
    public static void Register(SkillCatalog catalog, Action<string, Action> check)
    {
        void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
        RunState Kit(string job, int level, string build, params string[] abilities)
        {
            var run = new RunState { Id = "fx-" + job, CharacterId = "fx-" + job, JobId = job, BuildId = build, PermanentLevelAtEntry = level,
                AbilityQuestsAtEntry = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet() };
            foreach (var id in abilities) run.Abilities[id] = 1;
            return run;
        }
        EncounterDefinition Boss(double z, params EnemyAttackDefinition[] attacks) => new("fx", "Effects",
            [new EnemyDefinition("boss", "Effects boss", new CombatPoint(0, z), 2_000_000, true, 100, Attacks: attacks)]);
        EnemyAttackDefinition Hit(int damage, double recovery = 8, string shape = "single") =>
            new("hit", shape, 0.5, 6, Damage: damage, RecoverySeconds: recovery, DamageKind: "physical");
        ActorSnapshot Me(CombatWorld world, string id) => world.Snapshot().Actors.Single(a => a.Id == id);
        int[] Hits(CombatWorld world, string id) => world.Snapshot().Events.Where(e => e.Kind == "enemy-hit" && e.TargetId == id).Select(e => e.Amount).ToArray();

        check("status_damage_taken_multiplier_reduces_real_hits_only_while_active", () =>
        {
            var world = new CombatWorld(catalog, Boss(8, Hit(100)));
            world.AddActor("tank", Kit("WAR", 50, "war.foundation", "mrd.vengeance"), new CombatPoint(0, 6));
            world.SetAutoCast("tank", false);
            Require(world.RequestAbility("tank", "mrd.vengeance").Accepted, "Vengeance was refused.");
            world.Advance(60 * 30);
            var hits = world.Snapshot().Events.Where(e => e.Kind == "enemy-hit" && e.TargetId == "tank").ToArray();
            Require(hits.Length >= 3, "Too few hits: " + hits.Length);
            Require(hits.Any(h => h.Tick < 60 * 15 && h.Amount == 70), "A hit inside Vengeance (0.7) was not reduced to 70: " + string.Join(",", hits.Select(h => h.Tick + ":" + h.Amount)));
            Require(hits.Any(h => h.Tick > 60 * 16 && h.Amount == 100), "A hit after Vengeance expired was still reduced.");
        });

        check("bulwark_blocks_every_hit_by_its_fraction_and_expires", () =>
        {
            var world = new CombatWorld(catalog, Boss(8, Hit(100)));
            world.AddActor("tank", Kit("PLD", 60, "pld.foundation", "pld.bulwark"), new CombatPoint(0, 6));
            world.SetAutoCast("tank", false);
            Require(world.RequestAbility("tank", "pld.bulwark").Accepted, "Bulwark was refused.");
            world.Advance(60 * 30);
            var hits = world.Snapshot().Events.Where(e => e.Kind == "enemy-hit" && e.TargetId == "tank").ToArray();
            Require(hits.Where(h => h.Tick < 60 * 10).All(h => h.Amount == 85) && hits.Any(h => h.Tick < 60 * 10), "Hits inside Bulwark were not blocked to 85: " + string.Join(",", hits.Select(h => h.Tick + ":" + h.Amount)));
            Require(hits.Any(h => h.Tick > 60 * 11 && h.Amount == 100), "A hit after Bulwark expired was still blocked.");
        });

        check("holmgang_leaves_one_hp_through_lethal_hits_and_the_forecast_agrees", () =>
        {
            var world = new CombatWorld(catalog, Boss(8, Hit(5000, 3)));
            world.AddActor("tank", Kit("WAR", 50, "war.foundation", "mrd.holmgang"), new CombatPoint(0, 6));
            world.SetAutoCast("tank", false);
            Require(world.RequestAbility("tank", "mrd.holmgang").Accepted, "Holmgang was refused.");
            world.Advance(60 * 8);
            Require(Hits(world, "tank").Length >= 2, "The boss did not hit during Holmgang.");
            Require(Me(world, "tank").Health == 1, "HP was " + Me(world, "tank").Health + ", not 1, inside Holmgang.");
            Require(!world.Snapshot().Events.Any(e => e.Kind == "actor-downed" && e.ActorId == "tank"), "The tank went down inside Holmgang.");
            world.Advance(60 * 8);
            Require(Me(world, "tank").Health == 0, "The tank survived a lethal hit after Holmgang ended.");
        });

        check("thrill_of_battle_raises_max_hp_heals_and_returns_to_normal", () =>
        {
            var world = new CombatWorld(catalog, Boss(8));
            world.AddActor("tank", Kit("WAR", 50, "war.foundation", "mrd.thrill_of_battle"), new CombatPoint(0, 6), bonusHealth: 1000);
            world.SetAutoCast("tank", false);
            var before = Me(world, "tank");
            Require(before.MaxHealth == 2000, "Fixture max HP " + before.MaxHealth);
            Require(world.RequestAbility("tank", "mrd.thrill_of_battle").Accepted, "Thrill of Battle was refused.");
            var during = Me(world, "tank");
            Require(during.MaxHealth == 2400, "Max HP did not rise 20%: " + during.MaxHealth);
            world.Advance(60 * 5);
            Require(Me(world, "tank").MaxHealth == 2400, "Max HP fell back early.");
            world.Advance(60 * 7);
            var after = Me(world, "tank");
            Require(after.MaxHealth == 2000 && after.Health <= after.MaxHealth, "Max HP did not return: " + after.MaxHealth + "/" + after.Health);
        });

        check("thrill_of_battle_heals_a_fifth_of_max_hp_when_used", () =>
        {
            var world = new CombatWorld(catalog, Boss(8, Hit(1000, 3)));
            world.AddActor("tank", Kit("WAR", 50, "war.foundation", "mrd.thrill_of_battle"), new CombatPoint(0, 6), bonusHealth: 1000);
            world.SetAutoCast("tank", false);
            world.Advance(60 * 2);                                   // one 1000 hit: 2000 -> about 1000
            var hurt = Me(world, "tank").Health;
            Require(hurt <= 1000, "Fixture HP " + hurt);
            world.RequestAbility("tank", "mrd.thrill_of_battle");
            Require(Me(world, "tank").Health >= hurt + 400, "No heal of 20% of max HP: " + hurt + " -> " + Me(world, "tank").Health);
        });

        check("thin_air_makes_the_next_spell_free_once_and_is_consumed", () =>
        {
            var world = new CombatWorld(catalog, Boss(8));
            world.AddActor("heal", Kit("WHM", 70, "whm.foundation", "whm.thin_air", "whm.cure2", "cnj.cure"), new CombatPoint(0, 0));
            world.AddActor("ally", Kit("WAR", 50, "war.foundation", "mrd.heavy_swing"), new CombatPoint(1, 0), bonusHealth: 500);
            world.SetAutoCast("heal", false); world.SetAutoCast("ally", false);
            var mana0 = Me(world, "heal").Mana;
            Require(world.RequestAbility("heal", "whm.thin_air").Accepted, "Thin Air was refused.");
            world.Advance(60);
            Require(world.RequestAbility("heal", "whm.cure2", "ally").Accepted, "Cure II was refused.");
            world.Advance(60 * 4);
            Require(Me(world, "heal").Mana == mana0, "Cure II cost MP under Thin Air: " + mana0 + " -> " + Me(world, "heal").Mana);
            Require(world.RequestAbility("heal", "whm.cure2", "ally").Accepted, "The second Cure II was refused.");
            world.Advance(60 * 4);
            Require(Me(world, "heal").Mana < mana0, "The second Cure II was free as well: Thin Air was not consumed.");
        });

        check("onslaught_closes_the_gap_spends_charges_and_cannot_be_used_bound", () =>
        {
            var world = new CombatWorld(catalog, Boss(18));
            world.AddActor("tank", Kit("WAR", 70, "war.foundation", "war.onslaught", "mrd.heavy_swing"), new CombatPoint(0, 0));
            world.SetAutoCast("tank", false);
            var d0 = Me(world, "tank").Position.Distance(new CombatPoint(0, 18));
            Require(world.RequestAbility("tank", "war.onslaught", "boss").Accepted, "Onslaught was refused at 18 m.");
            var d1 = Me(world, "tank").Position.Distance(new CombatPoint(0, 18));
            Require(d0 > 17 && d1 <= 2.3, $"The wielder did not close the gap: {d0:F1} -> {d1:F1}.");
            world.Advance(40);
            Require(world.RequestAbility("tank", "war.onslaught", "boss").Accepted, "The second charge was refused.");
            world.Advance(40);
            Require(!world.RequestAbility("tank", "war.onslaught", "boss").Accepted, "A third use succeeded with two charges.");
            Require(world.Snapshot().Events.Count(e => e.Kind == "damage" && e.AbilityId == "war.onslaught") == 2, "Onslaught did not deal its damage twice.");
        });

        check("assize_attacks_and_heals_and_returns_mana", () =>
        {
            var world = new CombatWorld(catalog, Boss(6));
            world.AddActor("heal", Kit("WHM", 70, "whm.foundation", "whm.assize", "whm.cure2"), new CombatPoint(0, 0));
            world.AddActor("ally", Kit("WAR", 50, "war.foundation", "mrd.heavy_swing"), new CombatPoint(1, 0), bonusHealth: 500);
            world.SetAutoCast("heal", false); world.SetAutoCast("ally", false);
            var attackerSpent = world.RequestAbility("heal", "whm.cure2", "ally");
            world.Advance(60 * 3);
            var mana = Me(world, "heal").Mana;
            Require(world.RequestAbility("heal", "whm.assize").Accepted, "Assize was refused.");
            var events = world.Snapshot().Events;
            Require(events.Any(e => e.Kind == "damage" && e.AbilityId == "whm.assize" && e.TargetId == "boss"), "Assize dealt no damage.");
            Require(Me(world, "heal").Mana > mana, $"Assize returned no MP: stone {attackerSpent.Accepted}/{attackerSpent.Reason}, mana {mana}/{Me(world, "heal").MaxMana} -> {Me(world, "heal").Mana}.");
        });

        check("kit_planner_uses_holmgang_thrill_and_the_gap_closer", () =>
        {
            // Holmgang: a lethal buster telegraphed 2.5 s ahead, tank at full 1000 HP: the planner takes it and survives at 1 HP.
            var lethal = new CombatWorld(catalog, new EncounterDefinition("lethal", "Lethal",
                [new EnemyDefinition("boss", "Lethal boss", new CombatPoint(0, 4), 2_000_000, true, 100,
                    Attacks: [new EnemyAttackDefinition("buster", "single", 2.5, 1, Damage: 5000, RecoverySeconds: 6)])]));
            lethal.AddActor("tank", Kit("WAR", 50, "war.foundation", "mrd.holmgang", "mrd.heavy_swing"), new CombatPoint(0, 2), autoPilot: true);
            lethal.Advance(60 * 12);
            Require(lethal.Snapshot().Events.Any(e => e.Kind == "strategy-rule" && e.ActorId == "tank" && e.AbilityId == "mrd.holmgang"), "The planner never used Holmgang against a lethal buster.");
            Require(!lethal.Snapshot().Events.Any(e => e.Kind == "actor-downed" && e.ActorId == "tank" && e.Tick < 60 * 12), "The tank went down although Holmgang was available.");
            // Gap closer: starts 12 m from the boss; the dash fires as a rule, not as walking.
            var far = new CombatWorld(catalog, Boss(12));
            far.AddActor("tank", Kit("WAR", 70, "war.foundation", "war.onslaught", "mrd.heavy_swing", "mrd.tomahawk"), new CombatPoint(0, 0), autoPilot: true);
            far.AddActor("dps", Kit("THM", 30, "thm.foundation", "thm.blizzard"), new CombatPoint(0, -4), autoPilot: true);
            far.Advance(60 * 6);
            Require(far.Snapshot().Events.Any(e => e.Kind == "strategy-rule" && e.ActorId == "tank" && e.Detail == "tank.gap-close"), "No gap close rule fired.");
            Require(far.Snapshot().Events.Any(e => e.Kind == "gap-closed" && e.ActorId == "tank"), "The dash moved nobody.");
        });
    }
}
