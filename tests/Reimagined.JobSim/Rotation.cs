using System.Text;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// THM/BLM rotation goldens and rules-level assertions for the migrated elemental rotation (docs/auto-rotation-design.md
/// plan steps 5 and 6). Each scenario runs the real kit (data/jobs manifest, curated kits) against a stationary training
/// boss and records every GCD the actor starts with the MP before it. Assertions: every spell is affordable when started
/// (no Fire IV below its cost), no early Thunder refresh, no idle GCD, Flare Star when Astral Soul is full, and
/// build-limited pools keep looping between fire and ice. The golden file is compared byte for byte; rerun with
/// --update after an intended rotation change. Engineering evidence only: nothing here is client or human-play evidence.
/// </summary>
static class Rotation
{
    const int Seconds = 120;
    const long IdleGapTicks = 45; // planner lock 36 + margin 6 + 3 ticks slack

    sealed record Scenario(string Name, string Job, string Build, int Level, Func<SkillCatalog, RunState, RunState>? Edit = null);

    static RunState Without(SkillCatalog catalog, RunState run, string remove, string? add = null)
    {
        run.Abilities.Remove(remove);
        if (add is not null) run.Abilities[add] = 1;
        return run;
    }

    static readonly Scenario[] Scenarios =
    [
        new("THM L1", "THM", "thm.foundation", 1),
        new("THM L12", "THM", "thm.foundation", 12),
        new("THM L20", "THM", "thm.foundation", 20),
        new("THM L30", "THM", "thm.foundation", 30),
        new("THM L30 frugal", "THM", "thm.foundation", 30, (c, r) => { r.Abilities["thm.frugal_formula"] = 1; return r; }),
        new("BLM L35", "BLM", "blm.astral_artillery", 35),
        new("BLM L60", "BLM", "blm.astral_artillery", 60),
        new("BLM L72", "BLM", "blm.astral_artillery", 72),
        new("BLM L100", "BLM", "blm.astral_artillery", 100),
        new("BLM L60 Fire IV without Blizzard IV", "BLM", "blm.astral_artillery", 60, (c, r) => Without(c, r, "blm.blizzard_iv", "thm.blizzard")),
        new("BLM L60 Blizzard IV without Fire IV", "BLM", "blm.astral_artillery", 60, (c, r) => Without(c, r, "blm.fire_iv")),
        new("BLM L60 no Thunder III", "BLM", "blm.astral_artillery", 60, (c, r) => Without(c, r, "blm.thunder_iii")),
    ];

    public static int Run(string project, bool update)
    {
        var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var golden = new StringBuilder("# THM/BLM elemental rotation golden (JobSim rotation). tick action(TC id) mp-at-start (instants: before paying) af/ui/hearts/soul at the end of the start tick; "+" lines are oGCDs\n");
        var failures = new List<string>();
        foreach (var scenario in Scenarios)
        {
            var run = Golden.FullKit(catalog, scenario.Job, scenario.Build, scenario.Level, false, "rot");
            if (scenario.Edit is { } edit) run = edit(catalog, run);
            var world = new CombatWorld(catalog, Golden.Boss(false));
            world.AddActor("sim", run, new CombatPoint(0, 0));
            golden.Append("## ").Append(scenario.Name).Append(" [").Append(string.Join(',', run.Abilities.Keys)).Append("]\n");
            void Fail(string message) => failures.Add(scenario.Name + ": " + message);
            var before = world.Snapshot();
            long seen = before.Events.Count == 0 ? 0 : before.Events.Max(e => e.Sequence);
            long? available = null; long maxGap = 0; var gcds = 0; var swaps = 0;
            var dotExpiry = new Dictionary<string, long>();
            var soulFullSeen = false;
            for (var tick = 0; tick < Seconds * CombatWorld.TicksPerSecond; tick++)
            {
                var prior = before.Actors.Single(a => a.Id == "sim");
                world.Advance();
                var now = world.Snapshot();
                if (prior.Cast is null && prior.NextCastAt <= now.Tick && available is null) available = now.Tick;
                foreach (var e in now.Events.Where(e => e.Sequence > seen))
                {
                    seen = e.Sequence;
                    if (e.ActorId != "sim") continue;
                    if (e.Kind == "cast-cancelled") Fail($"tick {e.Tick} {e.AbilityId} cancelled: {e.Detail}");
                    if (e.Kind != "cast-started" || e.AbilityId is null) continue;
                    var ability = catalog.Ability(e.AbilityId);
                    gcds++;
                    if (available is { } since && gcds > 1) maxGap = Math.Max(maxGap, e.Tick - since);
                    available = null;
                    // MP when the cast starts: the previous hard cast has resolved by now; an instant pays in the same tick.
                    var paidNow = now.Events.FirstOrDefault(c => c.Kind == "cast-completed" && c.InstanceId == e.InstanceId)?.Amount ?? 0;
                    var self = now.Actors.Single(a => a.Id == "sim");
                    var mana = self.Mana + paidNow;
                    var cost = paidNow > 0 ? paidNow : self.SkillManaCosts?.GetValueOrDefault(e.AbilityId) ?? 0;
                    if (cost > mana) Fail($"tick {e.Tick} {e.AbilityId} started with {mana} MP below its cost {cost}");
                    // Astral Soul is lost on leaving fire: an owned Flare Star must be cast before any ice spell.
                    if (prior.AstralFire > 0 && Element(ability) == "ice" && prior.AstralSoulMaximum > 0 && prior.AstralSoul >= prior.AstralSoulMaximum &&
                        run.Abilities.Keys.Any(id => Number(catalog.Ability(id), "astralSoulCost") > 0))
                        soulFullSeen = true;
                    if (ability.Tags.Contains("dot") && e.TargetId is { } target)
                    {
                        var window = 3.0;
                        if (dotExpiry.TryGetValue(target, out var expires) && expires - e.Tick > window * CombatWorld.TicksPerSecond + 1)
                            Fail($"tick {e.Tick} {e.AbilityId} refreshed with {(expires - e.Tick) / 60.0:F2} s left");
                        dotExpiry[target] = e.Tick + (long)(Number(ability, "dotSeconds") * CombatWorld.TicksPerSecond);
                    }
                    if (prior.AstralFire > 0 && Element(ability) == "ice") swaps++;
                    golden.Append(e.Tick).Append(' ').Append(e.AbilityId).Append('(').Append(e.SourceActionId).Append(") mp=")
                        .Append(mana).Append(' ').Append(self.AstralFire).Append('/').Append(self.UmbralIce).Append('/')
                        .Append(self.UmbralHearts).Append('/').Append(self.AstralSoul).Append('\n');
                }
                foreach (var e in now.Events.Where(e => e.ActorId == "sim" && e.Kind == "utility-used" && e.Tick == now.Tick))
                    golden.Append(e.Tick).Append(" + ").Append(e.AbilityId).Append('(').Append(e.SourceActionId).Append(")\n");
                before = now;
            }
            if (maxGap > IdleGapTicks) Fail($"idle GCD: {maxGap} ticks between GCD-ready and the next GCD");
            if (soulFullSeen) Fail("left Astral Fire with full Astral Soul and an owned Flare Star");
            var hasFire = run.Abilities.Keys.Any(id => Element(catalog.Ability(id)) == "fire" && catalog.Ability(id).MinPermanentLevel <= scenario.Level);
            if (scenario.Level >= 2 && hasFire && swaps < 2) Fail($"only {swaps} fire-to-ice swaps in {Seconds} s");
            golden.Append("= gcds ").Append(gcds).Append(" maxIdleGap ").Append(maxGap).Append(" swaps ").Append(swaps).Append('\n');
        }
        var text = golden.ToString().Replace("\r\n", "\n");
        var expectedPath = Path.Combine(project, "tests/Reimagined.JobSim/rotation-golden.txt");
        var evidence = Path.Combine(Environment.GetEnvironmentVariable("REIMAGINED_JOBSIM_OUTPUT") ?? project, "evidence/jobs/rotation-golden-thm-blm.txt");
        Directory.CreateDirectory(Path.GetDirectoryName(evidence)!);
        File.WriteAllText(evidence, text);
        if (update) File.WriteAllText(expectedPath, text);
        else if (!File.Exists(expectedPath)) failures.Add("no golden at " + expectedPath + " (run with --update)");
        else if (File.ReadAllText(expectedPath).Replace("\r\n", "\n") != text) failures.Add("golden differs from " + expectedPath + "; see " + evidence);
        foreach (var failure in failures) Console.WriteLine("FAIL " + failure);
        Console.WriteLine($"rotation: {Scenarios.Length} scenarios, {failures.Count} failures -> {evidence}");
        return failures.Count == 0 ? 0 : 1;
    }

    static double Number(AbilityDefinition a, string key) =>
        a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;
    static string Element(AbilityDefinition a) =>
        a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty("element", out var v) && v.ValueKind == JsonValueKind.String
            ? v.GetString()! : a.Tags.Contains("fire") ? "fire" : a.Tags.Contains("ice") ? "ice" : "";
}
