using Reimagined.Combat;
using Reimagined.Runs;

// Engine regression. No server startup, client, save, service or fixture on disk.
try
{
    var catalog = JobData.LoadManifest(Path.Combine(args.Single(), "data", "jobs"));
    const string Player = "tester", Attempt = "one-attempt", Enemy = "qb5060.return", Phase = "archon-bound-local-v1";
    const int Tps = CombatWorld.TicksPerSecond;
    int count = 0;
    void Require(bool test, string name)
    {
        if (!test) throw new InvalidOperationException(name);
        count++;
    }

    RunState Run() => new()
    {
        Id = Attempt, JobId = "PGL", BuildId = catalog.Builds.First(b => b.JobIds.Contains("PGL")).Id,
        OriginalKit = true, PermanentLevelAtEntry = 1, AutoLimitBreak = false,
        Abilities = { ["pgl.bootshine"] = 1 }
    };

    EnemyDefinition Target(int hp, bool stage = true) =>
        new(Enemy, "Target", new(0, 1), hp, true, 0,
            Attacks: [new EnemyAttackDefinition("hit", "single", 1, 2, Damage: 1, RecoverySeconds: 2)],
            Phases: stage ? [new EnemyPhaseDefinition(Phase, 1.5 / hp, [])] : null, PursuitSpeed: 3, MeleeReach: 1.15);

    CombatWorld World(int hp, bool stage = true)
    {
        var world = new CombatWorld(catalog, rules: new CombatRules(SpecRotations: true));
        world.AddActor(Player, Run(), new(0, 0));
        world.SetAutoCast(Player, false);
        world.AddEnemy(Target(hp, stage), Player);
        return world;
    }

    int Hit(CombatWorld w, string target = Enemy)
    {
        var action = w.RequestAbility(Player, "pgl.bootshine", target);
        Require(action.Accepted, "bootshine: " + action.Reason);
        w.Advance(3 * Tps);
        Require(w.TryGetEnemy(target, out _, out var hp, out _), "missing target");
        return hp;
    }

    List<CombatEvent> Events(CombatWorld w)
    {
        var events = new List<CombatEvent>();
        w.EventsSince(0, events);
        return events;
    }

    // A matching string, actor ID or phase in another combat world never grants protection.
    foreach (int hp in new[] { 3, 10, 19 })
    {
        var ordinary = World(hp, false);
        Require(!ordinary.ReserveLastHealth(Player, Attempt, Enemy, Phase), "unmarked enemy armed");
        Require(Hit(ordinary) == 0, "unmarked lethal clamped");
        var disabled = World(hp);
        Require(Hit(disabled) == 0 && Events(disabled).Count(e => e.Kind == "enemy-defeated") == 1,
            "disabled lethal clamped");

        var w = World(hp);
        Require(!w.ReserveLastHealth("another", Attempt, Enemy, Phase) &&
            !w.ReserveLastHealth(Player, "wrong-run", Enemy, Phase) &&
            !w.ReserveLastHealth(Player, Attempt, "other", Phase) &&
            !w.ReserveLastHealth(Player, Attempt, Enemy, "different"), "foreign reservation");
        Require(w.ReserveLastHealth(Player, Attempt, Enemy, Phase), "arm");
        Require(!w.ReserveLastHealth(Player, Attempt, Enemy, Phase) &&
            !w.ResumeLastHealth(Player, Attempt, Enemy, Phase, 55, 60, out _), "duplicate / early resume");
        Require(Hit(w) == 1 && Hit(w) == 1, "lethal or repeated hit skipped checkpoint");
        var stopped = Events(w);
        Require(stopped.Single(e => e.Kind == "enemy-phase").Amount == 1 &&
            stopped.All(e => e.Kind != "enemy-defeated") &&
            stopped.Where(e => e.Kind == "damage").Sum(e => e.Amount) == hp - 1, "incorrect applied damage");
        Require(!w.ResumeLastHealth(Player, "wrong-run", Enemy, Phase, 55, 60, out _) &&
            !w.ResumeLastHealth(Player, Attempt, Enemy, "different", 55, 60, out _) &&
            !w.ResumeLastHealth(Player, Attempt, Enemy, Phase, 101, 60, out _), "unrelated resume");
        Require(w.ResumeLastHealth(Player, Attempt, Enemy, Phase, 55, 60, out int restored) &&
            restored == (hp * 55 + 99) / 100 && w.EncounterBound(Player, Enemy), "restore and bind");
        Require(!w.ResumeLastHealth(Player, Attempt, Enemy, Phase, 55, 60, out _), "second resume");
        w.SetMoveInput(Player, 1, 0);
        w.Advance(Tps);
        Require(w.TryGetActor(Player, out var feet, out _, out _) && feet.Distance(new(0, 0)) < .001, "bind movement");
        w.SetMoveInput(Player, 0, 0);
        Require(Hit(w) == 0, "melee unavailable when bound");
        Require(Events(w).Count(e => e.Kind == "enemy-phase-resumed") == 1 &&
            Events(w).Count(e => e.Kind == "enemy-defeated") == 1, "resume or death duplicated");
        Console.WriteLine($"PASS overkill: hp={hp}, ordinary/disabled=dead, armed=1, resumed={restored}, final=dead");
    }

    var replacement = World(10);
    Require(replacement.ReserveLastHealth(Player, Attempt, Enemy, Phase) &&
        replacement.RemoveEnemy(Enemy, "replaced"), "remove held enemy");
    replacement.AddEnemy(Target(10), Player);
    Require(Hit(replacement) == 0 && !replacement.ResumeLastHealth(Player, Attempt, Enemy, Phase, 55, 60, out _),
        "replacement inherited hold");

    var mixed = World(10);
    Require(mixed.ReserveLastHealth(Player, Attempt, Enemy, Phase), "arm mixed test");
    mixed.AddEnemy(Target(10) with { Id = "other" }, Player);
    Require(Hit(mixed, "other") == 0 && Hit(mixed) == 1, "same world unrelated target");

    var ko = World(10);
    Require(ko.ReserveLastHealth(Player, Attempt, Enemy, Phase) && Hit(ko) == 1, "arm KO test");
    ko.SetHealthForTestAid(Player, 0);
    Require(!ko.ResumeLastHealth(Player, Attempt, Enemy, Phase, 55, 60, out _), "downed player resumed");

    var changedActor = World(10);
    Require(changedActor.ReserveLastHealth(Player, Attempt, Enemy, Phase) && Hit(changedActor) == 1, "actor swap");
    changedActor.RemoveActor(Player);
    changedActor.AddActor(Player, Run(), new(0, 0));
    Require(!changedActor.ResumeLastHealth(Player, Attempt, Enemy, Phase, 55, 60, out _), "re-added actor resumed");

    var allies = World(10);
    allies.AddActor("other", Run(), new(0, 1));
    Require(!allies.ReserveLastHealth(Player, Attempt, Enemy, Phase), "party entered solo transition");
    var crowd = World(10);
    crowd.AddEnemy(Target(10) with { Id = "other" }, Player);
    Require(!crowd.ReserveLastHealth(Player, Attempt, Enemy, Phase), "group entered single-target transition");

    var nonlethal = World(10000);
    Require(nonlethal.ReserveLastHealth(Player, Attempt, Enemy, Phase), "arm nonlethal");
    var ordinaryHit = Hit(World(10000));
    Require(ordinaryHit is > 1 and < 10000 && Hit(nonlethal) == ordinaryHit &&
        !nonlethal.ResumeLastHealth(Player, Attempt, Enemy, Phase, 55, 60, out _), "nonlethal damage changed");

    var gap = World(10);
    Require(gap.ReserveLastHealth(Player, Attempt, Enemy, Phase) && Hit(gap) == 1, "arm chase test");
    gap.PlaceActor(Player, new(0, -9));
    Require(gap.ResumeLastHealth(Player, Attempt, Enemy, Phase, 55, 60, out _), "resume chase");
    gap.Advance(12 * Tps);
    Require(gap.TryGetEnemy(Enemy, out var enemyAt, out _, out _) && enemyAt.Distance(new(0, -9)) < 3 &&
        gap.EncounterBound(Player, Enemy) && Hit(gap) == 0, "boss must close to a bound melee player");
    Console.WriteLine($"PASS {count} checks. Combat engine only, no client or save.");
    FieldChecks.Run(Path.GetFullPath(args.Single()), catalog);
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine(error);
    return 1;
}
