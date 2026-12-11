using System.Text;
using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// Strategy simulator: every job's data strategy against a training dummy (single boss) and a 4-mob pack, at each strategy
/// bracket start and fixed anchor levels. Reports actions used, resource waste (overcapped gauge points), estimated idle GCDs
/// (GCD slots not filled by a GCD action at the base 2.5 s recast) and DPS. Engineering evidence only, not balance proof.
/// </summary>
static class Simulator
{
    static readonly int[] Anchors = [1, 15, 30, 50, 70, 90, 100];

    public static int Run(string dataDir, string output, int seconds)
    {
        var catalog = JobData.LoadManifest(dataDir);
        var text = new StringBuilder("job\tlevel\tbracket\tshape\tdps\thps\tgcds\tidleGcds\tovercap\tpartyDowns\tactions\n");
        foreach (var job in catalog.Jobs.OrderBy(j => j.Id, StringComparer.Ordinal))
        {
            var build = catalog.Builds.FirstOrDefault(b => b.JobIds.Contains(job.Id));
            if (build is null) continue;
            var strategy = catalog.Kits.TryGetValue(job.Id, out var kit) ? kit.Strategy : null;
            var levels = Anchors.Concat(strategy?.Brackets.Select(b => b.FromLevel) ?? []).Where(l => l >= Math.Max(1, job.PromotionLevel))
                .Distinct().Order().ToArray();
            foreach (var level in levels)
            foreach (var shape in new[] { "dummy", "pack", "party" })
            {
                var bracket = strategy?.Brackets.FirstOrDefault(b => b.FromLevel <= level && level <= b.ToLevel);
                var world = new CombatWorld(catalog, shape == "pack" ? Golden.Pack(false) : Golden.Boss(shape == "party"));
                var run = Golden.FullKit(catalog, job.Id, build.Id, level, true, "sim");
                world.AddActor("sim", run, new CombatPoint(0, shape == "pack" ? 6 : 7), autoPilot: true);
                if (shape == "party")
                {
                    // Companions at the same level: a WAR tank unless the job is a tank, a WHM healer unless the job is a healer.
                    var partyLevel = Math.Max(30, level);
                    if (job.PartyRole != "tank") world.AddActor("tank", Golden.FullKit(catalog, "WAR", "war.foundation", partyLevel, true, "tank"), new CombatPoint(-1, 8), autoPilot: true);
                    if (job.PartyRole != "healer") world.AddActor("healer", Golden.FullKit(catalog, "WHM", "whm.foundation", partyLevel, true, "healer"), new CombatPoint(2, 0), autoPilot: true);
                }
                var ticks = seconds * CombatWorld.TicksPerSecond;
                var trace = Environment.GetEnvironmentVariable("JOBSIM_TRACE") == $"{job.Id}/{level}/{shape}";
                long seen = 0; long damage = 0; long healed = 0; var overcap = 0; var gcds = 0; var downs = 0;
                var used = new SortedDictionary<string, int>(StringComparer.Ordinal);
                long firstHit = -1, lastTick = 0;
                void Drain(CombatSnapshot snap)
                {
                    foreach (var e in snap.Events.Where(e => e.Sequence > seen))
                    {
                        seen = e.Sequence;
                        if (trace) Console.WriteLine($"  {e.Tick} {e.Kind} {e.ActorId} {e.TargetId} {e.AbilityId} {e.Amount} {e.Detail}");
                        if (e.Kind == "actor-downed") downs++;
                        if (e.ActorId != "sim") continue;
                        if (e.Kind == "healed") healed += e.Amount;
                        if (e.Kind == "damage") { damage += e.Amount; if (firstHit < 0) firstHit = e.Tick; lastTick = e.Tick; }
                        if (e.Kind == "resource-overcapped") overcap += e.Amount;
                        if (e.Kind is "cast-completed" or "utility-used" && e.AbilityId is { } id)
                        {
                            used[id] = used.GetValueOrDefault(id) + 1;
                            var a = catalog.Ability(id);
                            if (e.Kind == "cast-completed" && !(a.Gameplay.TryGetProperty("ogcd", out var og) && og.ValueKind == System.Text.Json.JsonValueKind.True) &&
                                !(a.Gameplay.TryGetProperty("arrowChargeGroup", out var arrow) && arrow.ValueKind == System.Text.Json.JsonValueKind.Number && arrow.GetDouble() > 0)) gcds++;
                        }
                    }
                }
                for (var tick = 0; tick < ticks; tick++)
                {
                    world.Advance();
                    if (tick % 60 == 59) Drain(world.Snapshot());
                }
                Drain(world.Snapshot());
                var active = firstHit < 0 ? 0 : (ticks - firstHit) / (double)CombatWorld.TicksPerSecond;
                var slots = (int)Math.Floor(active / 2.5);
                var dps = active <= 0 ? 0 : damage / active;
                text.Append(job.Id).Append('\t').Append(level).Append('\t').Append(bracket is null ? "default" : $"{bracket.FromLevel}-{bracket.ToLevel}:{bracket.Status}")
                    .Append('\t').Append(shape).Append('\t').Append(dps.ToString("F0")).Append('\t')
                    .Append((healed / (double)seconds).ToString("F0")).Append('\t').Append(gcds).Append('\t')
                    .Append(Math.Max(0, slots - gcds)).Append('\t').Append(overcap).Append('\t').Append(downs).Append('\t')
                    .Append(string.Join(' ', used.Select(p => p.Key + "x" + p.Value))).Append('\n');
            }
        }
        File.WriteAllText(output, text.ToString());
        Console.Write(text);
        return 0;
    }
}
