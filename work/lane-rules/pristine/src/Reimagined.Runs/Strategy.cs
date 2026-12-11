using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Reimagined.Runs;

/// <summary>
/// Per-job planner data (data/jobs/strategies/&lt;job&gt;.json): level brackets of ordered steps. A step is a generic selector
/// (named in <see cref="StrategyConditions.Selectors"/>) or a rule: when every condition holds, try the listed abilities in order.
/// Conditions use a superset of the rotation-record vocabulary (work/job_rotations/SCHEMA.md); unknown syntax refuses to load.
/// </summary>
public sealed class StrategyFile
{
    public int SchemaVersion { get; init; } = 1;
    public string Job { get; init; } = "";
    public string? Note { get; init; }
    public List<StrategyBracketData> Brackets { get; init; } = [];
}

public sealed class StrategyBracketData
{
    public int FromLevel { get; init; }
    public int ToLevel { get; init; }
    /// <summary>recorded (from data/jobs/rotations), legacy (the pre-data planner order) or pending-reference (tooltip-derived).</summary>
    public string Status { get; init; } = "pending-reference";
    public string? Source { get; init; }
    public string? Note { get; init; }
    public List<StrategyStepData> Steps { get; init; } = [];
}

public sealed class StrategyStepData
{
    public string? Selector { get; init; }
    public string? Id { get; init; }
    public List<string> When { get; init; } = [];
    public List<string> Do { get; init; } = [];
    /// <summary>enemy (default), self, ally-lowest, ally-dead, cotank.</summary>
    public string Target { get; init; } = "enemy";
    /// <summary>oGCD rules only fire inside a weave window and do not end the planning step.</summary>
    public bool Weave { get; init; }
    public string? Note { get; init; }
    [System.Text.Json.Serialization.JsonIgnore] public List<StrategyCondition> Parsed { get; set; } = [];
}

public sealed record StrategyCondition(string Kind, string? Argument, string? Op, double Number, bool Negate, string? Mode);

public static class StrategyConditions
{
    public static readonly IReadOnlyList<string> DefaultSteps = ["heal-forecast", "cleanse", "acquire-target", "song", "charged-arrow",
        "haste-on-boss", "mitigation-on-telegraph", "barrier-when-low", "combo-heal", "area-sweep", "priority"];
    public static readonly IReadOnlySet<string> Selectors = DefaultSteps.ToHashSet(StringComparer.Ordinal);

    static readonly string[] Flags = ["target.boss", "moving", "in_combat", "target.exists", "burst.window", "tank.has_enmity",
        "combo.window", "incoming.tankbuster", "party.cotank.present", "party.healer.dead", "weave.window", "gcd.ready", "tank.role",
        "target.not_targeting_self", "target.casting", "incoming.raidwide", "enemy.casting.interruptible", "incoming.knockback",
        "enemy.on_other_than_self", "combat.in_melee_range", "not_in_combat", "party.debuff.cleansable", "combat.imminent",
        "enemy.in_melee_of_me"];
    static readonly string[] Numbers = ["level", "mp", "mp.pct", "self.hp.pct", "target.hp.pct", "party.lowest.hp.pct", "party.dead",
        "party.below.hp.pct", "target.ttk", "gcd.remaining", "combo.remaining", "time.since.combat.start", "party.member.hp.pct",
        "party.avg.hp.pct", "tank.hp.pct"];
    static readonly Regex Comparison = new(@"^(?<lhs>[a-z_.]+(\((?<m>[0-9.]+)\))?|(gauge|charges|status\.self|status\.target|cooldown\.remaining):[A-Za-z0-9_.\-]+(\.remaining)?)\s*(?<op>>=|<=|==|!=|>|<)\s*(?<n>-?[0-9.]+)s?$");
    static readonly Regex Keyed = new(@"^(?<kind>status\.self|status\.target|cooldown\.ready|combo\.last|can_use|status\.ally|ally\.has_debuff)\s*:\s*(?<arg>[^\s]+)(\s+(?<mode>present|absent))?$");

    public static StrategyCondition Parse(string text)
    {
        var source = text.Trim();
        var negate = false;
        if (source.StartsWith("not ", StringComparison.Ordinal)) { negate = true; source = source[4..].Trim(); }
        if (Flags.Contains(source)) return new(source, null, null, 0, negate, null);
        var keyed = Keyed.Match(source);
        if (keyed.Success)
            return new(keyed.Groups["kind"].Value, keyed.Groups["arg"].Value, null, 0, negate, keyed.Groups["mode"].Success ? keyed.Groups["mode"].Value : "present");
        var comparison = Comparison.Match(source);
        if (comparison.Success)
        {
            var lhs = comparison.Groups["lhs"].Value;
            var number = double.Parse(comparison.Groups["n"].Value, CultureInfo.InvariantCulture);
            string kind; string? argument = null;
            if (lhs.Contains(':'))
            {
                kind = lhs[..lhs.IndexOf(':')];
                argument = lhs[(lhs.IndexOf(':') + 1)..];
                if (argument.EndsWith(".remaining", StringComparison.Ordinal)) { argument = argument[..^10]; kind += ".remaining"; }
                if (kind is not ("gauge" or "charges" or "status.self.remaining" or "status.target.remaining" or "cooldown.remaining"))
                    throw new FormatException($"Unsupported condition '{text}'.");
            }
            else if (lhs.StartsWith("enemies.near.target(", StringComparison.Ordinal) || lhs.StartsWith("enemies.near.self(", StringComparison.Ordinal))
            { kind = lhs[..lhs.IndexOf('(')]; argument = comparison.Groups["m"].Value; }
            else if (Numbers.Contains(lhs)) kind = lhs;
            else throw new FormatException($"Unsupported condition '{text}'.");
            return new(kind, argument, comparison.Groups["op"].Value, number, negate, null);
        }
        // Rotation-record shorthand: status.self:<name> remaining<=Ns
        var remaining = Regex.Match(source, @"^(?<kind>status\.self|status\.target):(?<arg>[^\s]+)\s+remaining\s*(?<op><=|<|>=|>)\s*(?<n>[0-9.]+)s?$");
        if (remaining.Success)
            return new(remaining.Groups["kind"].Value + ".remaining", remaining.Groups["arg"].Value, remaining.Groups["op"].Value,
                double.Parse(remaining.Groups["n"].Value, CultureInfo.InvariantCulture), negate, null);
        throw new FormatException($"Unsupported condition '{text}'.");
    }

    public static bool Compare(double value, string op, double number) => op switch
    {
        ">=" => value >= number, "<=" => value <= number, ">" => value > number, "<" => value < number,
        "==" => Math.Abs(value - number) < 1e-9, "!=" => Math.Abs(value - number) >= 1e-9, _ => false
    };

    /// <summary>Loads and validates a job strategy file against the catalog. Returns errors; parses conditions in place.</summary>
    public static List<string> Validate(SkillCatalog catalog, JobDefinition job, StrategyFile file)
    {
        var errors = new List<string>();
        if (file.Job != job.Id) errors.Add($"E-strategy-job {file.Job} != {job.Id}");
        var expect = job.PromotionLevel > 1 ? job.PromotionLevel : 1;
        foreach (var bracket in file.Brackets.OrderBy(b => b.FromLevel))
        {
            if (bracket.FromLevel != expect || bracket.ToLevel < bracket.FromLevel)
                errors.Add($"E-strategy-bracket {bracket.FromLevel}-{bracket.ToLevel} does not continue from Lv{expect}");
            expect = bracket.ToLevel + 1;
            if (bracket.Status is not ("recorded" or "legacy" or "pending-reference")) errors.Add($"E-strategy-status {bracket.Status}");
            if (bracket.Steps.Count == 0) errors.Add($"E-strategy-empty {bracket.FromLevel}-{bracket.ToLevel}");
            foreach (var step in bracket.Steps)
            {
                if (step.Selector is { } selector)
                {
                    if (!Selectors.Contains(selector)) errors.Add($"E-strategy-selector {selector}");
                    continue;
                }
                if (step.Do.Count == 0) errors.Add($"E-strategy-rule {step.Id} has no actions");
                foreach (var id in step.Do)
                    if (!catalog.Abilities.Any(a => a.Id == id)) errors.Add($"E-strategy-ability {step.Id}: unknown {id}");
                    else if (!job.CanUseClassSkill(catalog.Ability(id))) errors.Add($"E-strategy-ability {step.Id}: {id} not usable by {job.Id}");
                if (step.Target is not ("enemy" or "self" or "ally-lowest" or "ally-dead" or "cotank"))
                    errors.Add($"E-strategy-target {step.Id}: {step.Target}");
                step.Parsed = [];
                foreach (var condition in step.When)
                {
                    try { step.Parsed.Add(Parse(condition)); }
                    catch (FormatException e) { errors.Add($"E-strategy-condition {step.Id}: {e.Message}"); }
                }
            }
        }
        if (expect != 101) errors.Add($"E-strategy-bracket brackets end at Lv{expect - 1}, must reach 100");
        return errors;
    }

    public static StrategyFile Read(string path) => JsonSerializer.Deserialize<StrategyFile>(File.ReadAllText(path), Json.Options)
        ?? throw new InvalidDataException("Empty strategy " + path);
}
