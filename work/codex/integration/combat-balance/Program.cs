// Offline, synthetic Bridge + FieldWorlds checks. No client, live profile, socket or injected death.
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

try { return Balance.Run(args); }
catch (Exception error) { Console.Error.WriteLine(error); return 1; }

internal static class Balance
{
    static readonly string Root = Directory.GetCurrentDirectory();
    static readonly string Work = Path.Combine(Root, "work/e27/suite/field-balance");
    const BindingFlags Detail = BindingFlags.Instance | BindingFlags.NonPublic;
    static readonly List<Result> Rows = [];
    static readonly TextWriter Output = Console.Out;
    static int checks;
    static long next;
    static T Get<T>(object owner, string key) =>
        (T)(owner.GetType().GetField(key, Detail)?.GetValue(owner) ?? throw new InvalidOperationException(key));
    static void Require(bool ok, string what)
    {
        checks++;
        if (!ok) throw new InvalidDataException(what);
    }

    static void Profile()
    {
        foreach (var name in Environment.GetEnvironmentVariables().Keys.OfType<string>().Where(k => k.StartsWith("OF_")))
            Environment.SetEnvironmentVariable(name, null);
        Environment.SetEnvironmentVariable("OF_LOCAL_SERVICES", "systems");
        Environment.SetEnvironmentVariable("OF_FIELD_NONCE", "balance-test-v1");
        var type = typeof(Bridge).Assembly.GetType("Reimagined.OriginalFront.LocalServiceProfile", true)!;
        var apply = type.GetMethod("Apply", BindingFlags.Static | BindingFlags.NonPublic)!;
        Require((bool)apply.Invoke(null, null)!, "service selector");
        foreach (var name in new[] { "DUTY", "DUTY_HP_REFERENCE", "DUTY_HP_ESTIMATES", "DUTY_HP_HISTORICAL",
                "MOB_SKILLS", "FIELD_ACTION_RANGE", "DUTY_CAST_TRIAL", "DUTY_COMPANION_DODGE", "COPPERBELL_ARENA" })
            Require(Environment.GetEnvironmentVariable("OF_" + name) == "1", "profile flag " + name);
    }

    // Test fixture only. Grant the existing quest unlock in a fresh in-memory character.
    static void Register(Bridge h, int cfc)
    {
        var d = Get<DutyHost>(h, "dutyHost");
        int unlock = d.Catalog.Duties[cfc].UnlockQuest;
        var store = Get<object>(Get<RunService>(h, "runs"), "store");
        var op = new Operation($"balance-{++next}", Bridge.Owner, h.CharacterId);
        Func<object, bool> completed = state =>
        {
            var careers = (SortedDictionary<string, Career>)state.GetType().GetProperty("Careers")!.GetValue(state)!;
            var character = careers[h.CharacterId];
            Require(character.OwnerId == Bridge.Owner, "owner");
            character.ClientQuests = new ClientQuestLog();
            character.ClientQuests.Completed.Add(unlock);
            return true;
        };
        var change = store.GetType().GetMethod("Mutate")!.MakeGenericMethod(typeof(bool));
        Require((bool)change.Invoke(store, [op, new { unlock }, completed])!, "setup");
        foreach (var kind in new[] { "register", "commence" })
        {
            var id = ++next;
            h.Handle(new JsonObject { ["type"] = "duty-op", ["op"] = kind, ["cfc"] = cfc, ["ctx"] = id });
            var reply = h.Drain().Select(s => JsonNode.Parse(s)!).Single(x => (long?)x["ctx"] == id);
            Require((bool?)reply["accepted"] == true, $"{kind} {cfc} {reply["reason"]}");
        }
        h.Handle(new JsonObject { ["type"] = "ready" });
        h.Drain().ToArray();
        Require(h.InDutyWorld && h.DutyWorldSummary().Members == 4, "party");
    }

    static double Plane(Vector3 a, Vector3 b) =>
        Math.Sqrt(Math.Pow(a.X - b.X, 2) + Math.Pow(a.Z - b.Z, 2));
    static Vector3? At(FieldTerritory area, FieldSpawn spawn, double distance, double angle)
    {
        var feet = spawn.Home + new Vector3((float)(Math.Sin(angle)*distance), 0, (float)(Math.Cos(angle)*distance));
        var pos = FieldTerritory.Stand(area.Map.Collision, feet, 2, 3);
        var eye = Vector3.UnitY * PcbCombatGeometry.SightHeight;
        if (pos == null || Math.Abs(Plane(pos.Value, spawn.Home) - distance) > .08 ||
            !area.Map.Collision.World.HasLineOfSight(spawn.Home + eye, pos.Value + eye)) return null;
        return pos;
    }

    sealed record Sample(int Cfc, int Zone, long Site, bool Dodge, int Seconds, bool ObserveAlone=false, bool AtReach=false);
    sealed record Launch(long Tick, double Distance, double Height, bool Visible, double Melee, double? Radius, double? FieldStart, bool? Auto);
    sealed record Seen(int Action, string Key, string Shape, int WarnTicks, int Damage, int PlayerHits,
        int AllyHits, int InAtStart, int Escaped, long DodgeSteps, Launch Start);
    sealed record Result(Sample Test, int Base, int Name, int Hp, string Sense, double RawRange, double Scaled,
        double Outer, double Inner, bool Natural, bool Manual, int PlayerDamageEvents, int AllyDamageEvents,
        long DodgeSteps, int Recoveries, Seen[] Attacks);

    static Result Test(Sample test)
    {
        var scratch = Path.Combine(Work, "of-selftest-" + Guid.NewGuid().ToString("N"));
        Require(!Directory.Exists(scratch), "scratch exists");
        Directory.CreateDirectory(scratch);
        using var log = new StreamWriter(Path.Combine(scratch, "synthetic.log"));
        Console.SetOut(log);
        try
        {
            var launch = new Reimagined.OriginalFront.Args(Root, scratch, 0, test.Cfc == 0 ? test.Zone : 130,
                false, 0, true, "BalanceTest", false, TestCareerLevel:21, ClientTimed:false, NativeMove:false);
            using var h = new Bridge(launch);
            h.Load();
            h.Handle(new JsonObject { ["type"] = "hello" });
            h.Handle(new JsonObject { ["type"] = "ready" });
            h.Drain().ToArray();
            var actor = h.CharacterId;
            var fields = Get<FieldWorlds>(h, "fields");
            var runs = Get<RunService>(h, "runs");
            var dodge = typeof(FieldWorlds).GetProperty("DutyCompanionDodge", Detail)!;
            Require((bool)dodge.GetValue(fields)!, "dodge not enabled");
            if (!test.Dodge) dodge.SetValue(fields, false); // local negative control, all other settings unchanged
            if (test.Cfc > 0) Register(h, test.Cfc);
            Require(fields.TerritoryOf(actor) == test.Zone, "zone");
            var area = fields.Territories[test.Zone];
            var spawn = area.Spawns.Single(s => s.InstanceId == test.Site);
            var live = fields.DirectorMobs(actor).Single(s => s.InstanceId == test.Site);
            Require(!live.Held && !live.Dead && !live.Engaged, "target must be live and idle at entry");
            var world = (CombatWorld)typeof(FieldWorlds).GetMethod("WorldOf", Detail)!.Invoke(fields, [actor])!;
            if (test.ObserveAlone)
            {
                // Separate time-to-cast control only. Apply no damage or simulated kills.
                foreach (var kind in new[] { "territory-auto", "territory-companions" })
                    Require(fields.Command(runs.GetCharacter(Bridge.Owner, actor).Career, new Operation($"observer-{++next}", Bridge.Owner, actor),
                        kind, JsonSerializer.SerializeToElement(new { enabled=false }), Get<long>(h, "tick"), out _), "observer");
            }
            var members = world.Snapshot().Actors.Select(a => a.Id).ToArray();
            Require(members.Length == (test.ObserveAlone || test.Cfc == 0 ? 1 : 4), "party size");
            var allies = members.Where(x => x != actor).ToHashSet();
            var career = runs.GetCharacter(Bridge.Owner, actor).Career;
            var level = runs.PermanentLevel(career, career.SelectedJobId);
            Require(level == 21, "synthetic level");
            var sense = spawn.Aggro;
            var range = sense switch { "vision" => spawn.SightRange, "hearing" => spawn.HearingRange, _ => 0 };
            var scale = FieldWorlds.DetectionScale(level, spawn.Level, fields.LevelSync.GetValueOrDefault(test.Zone));
            var scaled = scale*range;
            Output.WriteLine($"CFC {test.Cfc} {test.Site} {sense} {range}=>{scaled} level={spawn.Level} hp={spawn.Template.MaxHealth} " +
                $"skills={string.Join(',', spawn.Template.Attacks!.Select(a => a.ActionId))} party={members.Length} dodge={test.Dodge}");
            bool Engaged() => fields.DirectorMobs(actor).Single(s => s.InstanceId == test.Site).Engaged;
            void Step()
            {
                h.Tick();
                h.Drain().ToArray();
            }
            // Probe two grounded points without any attack command. Vision samples stay within 30 degrees.
            double outside = scaled > 0 ? scaled + .5 : 4;
            double inside = test.AtReach ? .9 : scaled > 0 ? scaled - .5 : 1;
            Vector3? far = null, near = null;
            int tries = sense == "vision" ? 12 : 72;
            for (int i = 0; i < tries; i++)
            {
                var angle = spawn.Facing + (i%2 == 0 ? 1 : -1)*((i+1)/2)*Math.PI/36;
                far = At(area, spawn, outside, angle);
                near = At(area, spawn, inside, angle);
                if (far != null && near != null) break;
            }
            Require(far != null && near != null, "ground sample " + test.Site);
            fields.Relocate(actor, far!.Value, 0, Get<long>(h, "tick"));
            Step();
            Require(!Engaged(), "aggro beyond range");
            if (sense == "vision" && scaled > 0)
            {
                // Idle enemies turn as they start to wander. Face the actual
                // moving body, never the initial orientation in the layout.
                Step();
                Require(!Engaged(), "premature vision aggro");
                FieldSpawn Current()
                {
                    var point = fields.View(career, Get<long>(h, "tick"))!.Monsters.Single(m => m.Id == spawn.Id);
                    return spawn with { Home = new((float)point.X, (float)point.Y, (float)point.Z), Facing = point.Facing };
                }
                Vector3 Point(double offset)
                {
                    var now = Current();
                    for (int i = 0; i < 12; i++)
                    {
                        var angle = now.Facing + offset + (i%2 == 0 ? 1 : -1)*((i+1)/2)*Math.PI/36;
                        if (At(area, now, inside, angle) is { } visible) return visible;
                    }
                    throw new InvalidDataException("no standable sample after wandering");
                }
                if (inside > 1.5)
                {
                    fields.Relocate(actor, Point(Math.PI), 0, Get<long>(h, "tick"));
                    Step();
                    Require(!Engaged(), "vision aggro from behind");
                }
                near = Point(0);
            }
            fields.Relocate(actor, near!.Value, 0, Get<long>(h, "tick"));
            Step();
            bool natural = Engaged();
            Require(natural == (scaled > 0), "natural detection " + test.Site);
            if (!natural)
            {
                var request = new Operation($"attack-{++next}", Bridge.Owner, actor);
                Require(fields.Command(career, request, "territory-engage", JsonSerializer.SerializeToElement(new {targetId=spawn.Id}),
                    Get<long>(h, "tick"), out _) && Engaged(), "explicit engagement");
            }
            var danger = typeof(CombatWorld).GetMethod("InTelegraph", BindingFlags.Static | BindingFlags.NonPublic)!
                .CreateDelegate<Func<CombatPoint, TelegraphSnapshot, bool>>();
            bool In(string id, TelegraphSnapshot telegraph) =>
                world.TryGetActor(id, out var p, out var health, out _) && health > 0 && danger(p, telegraph);
            var geometry = new PcbCombatGeometry(area.Map.Collision, Vector3.Zero) { Regions = area.Regions };
            Launch? launchAt = null;
            var attacks = new List<Seen>();
            var events = new List<CombatEvent>();
            var unsafeAtStart = new HashSet<string>();
            var hits = new HashSet<string>();
            long cursor = world.LastEventSequence, steering = fields.DutyDodgeTicks;
            long attackSteering = steering;
            string? instance = null;
            var damage = 0;
            var distanceLog = new List<string>();
            int humanTurns = 0, allyTurns = 0;
            for (int t = 0; t < test.Seconds * CombatWorld.TicksPerSecond; t++)
            {
                Step();
                world.EventsSince(cursor, events);
                cursor = world.LastEventSequence;
                foreach (var e in events)
                {
                    if (e.TargetId == spawn.Id && e.Kind == "damage" && e.Amount > 0)
                    {
                        if (e.ActorId == actor) humanTurns++;
                        if (allies.Contains(e.ActorId)) allyTurns++;
                    }
                    if (e.ActorId != spawn.Id || e.AttackFootprint is not { } warning) continue;
                    switch (e.Kind)
                    {
                        case "enemy-telegraph":
                            instance = e.InstanceId;
                            if (e.TargetId == null || !world.TryGetEnemy(spawn.Id, out var caster, out _, out _) ||
                                !world.TryGetActor(e.TargetId, out var aimed, out _, out _))
                                throw new InvalidDataException("missing cast positions");
                            var kit = spawn.Template.Attacks?.FirstOrDefault(a => a.ActionId == e.SourceActionId &&
                                a.Id == warning.AttackId);
                            launchAt = new Launch(warning.StartedAt, caster.Distance(aimed), Math.Abs(caster.Y - aimed.Y),
                                geometry.HasLineOfSight(caster, aimed), spawn.Template.MeleeReach, kit?.Radius, kit?.FieldStartRange, kit?.IsAuto);
                            attackSteering = fields.DutyDodgeTicks;
                            unsafeAtStart = allies.Where(a => In(a, warning)).ToHashSet();
                            hits.Clear(); damage = 0;
                            break;
                        case "enemy-hit":
                            Require(instance == e.InstanceId && members.Contains(e.TargetId), "matching hit");
                            Require(hits.Add(e.TargetId!), "duplicate hit");
                            damage += e.Amount;
                            break;
                        case "enemy-attack-resolved":
                            Require(instance == e.InstanceId, "matching resolved cast");
                            if (!test.Dodge && e.SourceActionId is 987 or 28762 or 28763 or 28760)
                                Require(unsafeAtStart.SetEquals(hits.Where(allies.Contains)), "wrong ally in control");
                            int outCount = unsafeAtStart.Count(a => !hits.Contains(a) &&
                                world.TryGetActor(a, out var pos, out var hp, out _) && hp > 0 && !danger(pos, warning));
                            attacks.Add(new Seen(e.SourceActionId, warning.AttackId, warning.Shape,
                                checked((int)(warning.ResolvesAt-warning.StartedAt)), damage,
                                hits.Contains(actor) ? 1 : 0, hits.Count(allies.Contains), unsafeAtStart.Count,
                                outCount, fields.DutyDodgeTicks-attackSteering,
                                launchAt ?? throw new InvalidDataException("missing launch")));
                            launchAt = null;
                            instance = null;
                            break;
                    }
                }
                if (!world.TryGetEnemy(spawn.Id, out var enemy, out int health, out _) || health <= 0 || h.PartyDown) break;
                if (t % CombatWorld.TicksPerSecond == 0 && world.EnemyTarget(spawn.Id) is { } target &&
                    world.TryGetActor(target, out var pos, out _, out _))
                {
                    double gap = pos.Distance(enemy);
                    var start = new Vector3((float)enemy.X,(float)enemy.Y,(float)enemy.Z);
                    var finish = new Vector3((float)pos.X,(float)pos.Y,(float)pos.Z);
                    var clear = fields.DirectlyWalkable(actor, start, finish);
                    var visible = geometry.HasLineOfSight(enemy, pos);
                    distanceLog.Add($"{gap:F4}{(clear ? "" : "!")}");
                    log.WriteLine($"tick={world.Tick} gap={gap:F6} allowed={spawn.Template.MeleeReach:F6} enemy={start} target={finish} walk={clear} los={visible}");
                }
            }
            if (test.Cfc == 0 || attacks.Count == 0) Output.WriteLine("  pursuit: " + string.Join(" ", distanceLog));
            var result = new Result(test, spawn.BNpcBaseId, spawn.BNpcNameId, spawn.Template.MaxHealth, sense, range, scaled,
                outside, inside, natural, !natural, humanTurns, allyTurns, fields.DutyDodgeTicks-steering, fields.StrandRecoveries, attacks.ToArray());
            Output.WriteLine($"  natural={natural} player={humanTurns} allies={allyTurns} steps={result.DodgeSteps} " +
                $"attacks={string.Join(',', attacks.Select(a => $"{a.Action}@{a.Start.Distance:F3}:{a.InAtStart}/{a.Escaped}/{a.AllyHits}:{a.Damage}"))}");
            return result;
        }
        finally { Console.SetOut(Output); }
    }

    public static int Run(string[] args)
    {
        bool range = args is ["--range"];
        if (args.Length != 0 && !range) throw new ArgumentException("expected --range or no arguments");
        Profile();
        Sample[] scenarios = [
            new(0,140,3928940,true,24), new(0,140,3928940,true,24,true,true),
            new(0,140,3928013,true,14),
            new(4,1036,3725390,true,22), new(4,1036,3725390,true,22,true),
            new(4,1036,3725935,true,22,true), new(2,1037,1332316,true,34),
            new(3,1038,2790179,true,28), new(3,1038,2790304,true,38),
            new(56,1045,4126276,true,18),
            new(2,1037,1332316,false,34), new(3,1038,2790304,false,38)
        ];
        int failed = 0;
        foreach (var test in scenarios)
        {
            try { Rows.Add(Test(test)); }
            catch (Exception e)
            {
                failed++;
                Console.Error.WriteLine($"{test}: {e.GetType().Name} {e.Message} {e.StackTrace?.Split('\n').FirstOrDefault()}");
            }
        }
        File.WriteAllText(Path.Combine(Work, range ? "observations-range.json" : "observations.json"), JsonSerializer.Serialize(Rows, new JsonSerializerOptions { WriteIndented=true }));
        Require(failed == 0 && Rows.Count == scenarios.Length, $"{failed} scenarios failed");
        var hearing = Rows.Single(r => r.Test.Cfc==4 && !r.Test.ObserveAlone);
        Require(hearing.Natural && hearing.Scaled == 7 && hearing.Outer == 7.5 && hearing.Inner == 6.5 &&
            hearing.PlayerDamageEvents > 0 && hearing.AllyDamageEvents > 0, "4 compatible hearing and response");
        foreach (var (site, skill) in new[] { (3725390,378), (3725935,907) })
        {
            var solo = Rows.Single(r => r.Test.Site == site && r.Test.ObserveAlone);
            Require(solo.Natural && solo.PlayerDamageEvents == 0 && solo.AllyDamageEvents == 0 &&
                solo.Attacks.Any(x => x.Action == skill && x.WarnTicks == 0 && x.Damage > 0), $"instant {skill}");
        }
        var vision = Rows.Single(r => r.Test.Site == 3928940 && !r.Test.AtReach);
        Require(vision.Natural && vision.Scaled==14 && vision.Outer == 14.5 && vision.Inner == 13.5, "vision");
        var immunity = Rows.Single(r => r.Test.Site == 3928013);
        Require(immunity.Sense=="vision" && !immunity.Natural && immunity.Manual && immunity.Scaled==0 &&
            immunity.Attacks.Any(x => x.Action == 510 && x.WarnTicks == 0 && x.Damage > 0) &&
            immunity.Attacks.Any(x => x.Action == 511 && x.WarnTicks > 0 && x.Damage > 0),
            "field lower-level immunity");
        var field = Rows.Single(r => r.Test.Cfc == 0 && r.Test.AtReach);
        Require(field.Natural && field.Sense == "vision" && field.Scaled==14 &&
            field.Attacks.Any(x => x.Action == 7 && x.Start.Auto == true) &&
            field.Attacks.Any(x => x.Action == 422 && x.WarnTicks > 0 && x.Damage > 0), "field cast");
        var autos = Rows.SelectMany(r => r.Attacks).Where(x => x.Start.Auto == true).ToList();
        Require(autos.Any(a => a.Action == 7) && autos.All(x => x.Start.Distance <= x.Start.Melee + .001),
            "basic strikes must still close to melee");
        if (range)
        {
            var casts = vision.Attacks.Where(x => x.Action == 422).ToArray();
            Require(casts.Any(x => x.WarnTicks == 2.5 * CombatWorld.TicksPerSecond && x.PlayerHits == 1 &&
                x.Damage > 0 && x.Start.Distance > x.Start.Melee + .001), "3928940 stalled outside melee");
            Require(casts.All(x => x.Shape == "cone" && x.Start.Auto == false && x.Start.Radius is { } reach &&
                x.Start.FieldStart is > 0 && x.Start.Distance <= x.Start.FieldStart && x.Start.Distance <= reach &&
                x.Start.Height <= FieldWorlds.EngageVerticalLimit && x.Start.Visible), "3928940 cast bounds");
        }
        var ifrit = Rows.Single(r => r.Test.Cfc == 56);
        Require(!ifrit.Natural && ifrit.Name == 1185 && ifrit.Base == 207 && ifrit.Hp == 12800 &&
            ifrit.Attacks.Any(a => a.Damage > 0) && ifrit.Attacks.All(a => a.Action == 0 && a.Key == "field-strike"),
            "56 expected generic fallback, review if a validated kit is added");
        foreach (var (site,skill,seconds) in new[] { (1332316,987,5), (2790179,28546,4), (2790304,28762,6), (2790304,28763,4), (2790304,28760,6) })
        {
            var active = Rows.Single(r => r.Test.Site == site && r.Test.Dodge);
            var dodged = active.Attacks.First(a => a.Action == skill);
            Require(!active.Natural && active.PlayerDamageEvents > 0 && active.AllyDamageEvents > 0 &&
                dodged.WarnTicks == seconds*CombatWorld.TicksPerSecond && dodged.DodgeSteps > 0 &&
                dodged.InAtStart > 0 && dodged.Escaped == dodged.InAtStart && dodged.AllyHits == 0 &&
                active.Recoveries == 0, $"avoid {skill}");
            if (site == 2790179) continue;
            var control = Rows.Single(r => r.Test.Site == site && !r.Test.Dodge);
            var hit = control.Attacks.First(a => a.Action == skill);
            Require(control.Hp == active.Hp && control.Base == active.Base && control.DodgeSteps == 0 &&
                hit.WarnTicks == dodged.WarnTicks && hit.Damage > 0 && hit.InAtStart == dodged.InAtStart &&
                hit.AllyHits == hit.InAtStart && hit.Escaped == 0 && control.Recoveries == 0, $"control {skill}");
        }
        Console.WriteLine($"PASS {(range ? "range" : "baseline")} {Rows.Count} combat probes / {checks} checks");
        return 0;
    }
}
