using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E27 lane rotation-GLA: per-class overlay for the generated spec rotations of 劍術士 (GLA) and the job it becomes at Lv30, 騎士 (PLD).
/// The generated files (data/jobs/spec-rotations/gla.json, pld.json) stay untouched ("do not edit by hand"); this applies the rules in
/// data/jobs/spec-overlays/&lt;job&gt;.json on top, bracket by bracket. Inert until registered: nothing calls it except the one-line hook
/// the integrator adds in JobData.LoadManifest, and even then it only acts when OF_GLA_SPEC_OVERLAY=1 (default off) or when a caller
/// passes enabled: true (the lane checks). Every op covers whole brackets; a bracket that straddles an op's level range refuses to load,
/// so a regenerated spec with different bracket edges is caught instead of half-applied.
/// </summary>
public static class GlaSpecOverlay
{
    public const string Switch = "OF_GLA_SPEC_OVERLAY";
    public static readonly string[] Jobs = ["gla", "pld"];

    public static string PathFor(string jobsDirectory, string abbr) => Path.Combine(jobsDirectory, "spec-overlays", abbr + ".json");

    /// <summary>Returns <paramref name="spec"/> with the overlay applied, or the same instance when the job has no overlay or the switch is off.</summary>
    public static SpecRotationFile Apply(SpecRotationFile spec, string jobsDirectory, string abbr, bool? enabled = null)
    {
        if (!Jobs.Contains(abbr, StringComparer.Ordinal)) return spec;
        if (!(enabled ?? Environment.GetEnvironmentVariable(Switch) == "1")) return spec;
        var path = PathFor(jobsDirectory, abbr);
        if (!File.Exists(path)) return spec;
        var overlay = JsonSerializer.Deserialize<SpecOverlayFile>(File.ReadAllText(path), Json.Options)
            ?? throw new InvalidDataException("Empty spec overlay " + path);
        return Apply(spec, overlay);
    }

    public static SpecRotationFile Apply(SpecRotationFile spec, SpecOverlayFile overlay)
    {
        if (!string.Equals(overlay.Job, spec.Job, StringComparison.Ordinal))
            throw new InvalidDataException($"spec overlay job {overlay.Job} != spec job {spec.Job}");
        var brackets = spec.Brackets.ToList();
        foreach (var op in overlay.Ops)
        {
            if (op.ToLevel < op.FromLevel) throw new InvalidDataException($"spec overlay {op.Id}: empty level range");
            var hits = 0;
            for (var i = 0; i < brackets.Count; i++)
            {
                var b = brackets[i];
                var overlaps = b.FromLevel <= op.ToLevel && op.FromLevel <= b.ToLevel;
                if (!overlaps) continue;
                if (b.FromLevel < op.FromLevel || b.ToLevel > op.ToLevel)
                    throw new InvalidDataException($"spec overlay {op.Id}: bracket {b.FromLevel}-{b.ToLevel} straddles {op.FromLevel}-{op.ToLevel}");
                brackets[i] = ApplyOp(b, op);
                hits++;
            }
            if (hits == 0) throw new InvalidDataException($"spec overlay {op.Id}: no bracket in {op.FromLevel}-{op.ToLevel}");
        }
        return new SpecRotationFile
        {
            SchemaVersion = spec.SchemaVersion, Job = spec.Job, Rule = spec.Rule + "+" + overlay.Rule,
            Note = spec.Note + " | overlay " + overlay.Rule, Brackets = brackets,
        };
    }

    static SpecBracket ApplyOp(SpecBracket b, SpecOverlayOp op)
    {
        List<SpecEntry>? Edit(string name, List<SpecEntry>? list)
        {
            if (list is null) return null;
            var result = list.Select(e => Rewrite(name, e, op)).ToList();
            foreach (var insert in op.InsertAfter.Where(x => x.List == name))
            {
                var at = result.FindIndex(e => e.Do == insert.After && (insert.AfterWhen is null || e.When.SequenceEqual(insert.AfterWhen)));
                if (at < 0) throw new InvalidDataException($"spec overlay {op.Id}: {b.FromLevel}.{name} has no {insert.After} to insert after");
                result.Insert(at + 1, insert.Entry.Copy());
            }
            foreach (var append in op.Append.Where(x => x.List == name))
                if (!result.Any(e => e.Do == append.Entry.Do && e.When.SequenceEqual(append.Entry.When))) result.Add(append.Entry.Copy());
            return result;
        }
        foreach (var r in op.RewriteWhen)
        {
            var list = r.List switch { "st" => b.St, "solo" => b.Solo, "ogcd" => b.Ogcd, "soloOgcd" => b.SoloOgcd, "aoe" => b.Aoe, _ => null };
            if (list is null || !list.Any(e => e.Do == r.Do && e.When.Contains(r.From)))
                throw new InvalidDataException($"spec overlay {op.Id}: {b.FromLevel}.{r.List} {r.Do} has no condition '{r.From}'");
        }
        // addWhen: each named ability must sit in at least one of the lists the op names for it in this bracket (an empty or absent
        // optional list such as soloOgcd is fine as long as another named list holds the entry).
        foreach (var group in op.AddWhen.GroupBy(a => a.Do))
        {
            var found = group.Any(a => (a.List switch { "st" => b.St, "solo" => b.Solo, "ogcd" => b.Ogcd, "soloOgcd" => b.SoloOgcd, "aoe" => b.Aoe,
                _ => throw new InvalidDataException($"spec overlay {op.Id}: list {a.List}") })?.Any(e => e.Do == a.Do) == true);
            if (!found) throw new InvalidDataException($"spec overlay {op.Id}: bracket {b.FromLevel} has no {group.Key} in {string.Join("/", group.Select(a => a.List))}");
        }
        return new SpecBracket
        {
            FromLevel = b.FromLevel, ToLevel = b.ToLevel, Source = b.Source + " + overlay " + op.Id, Fidelity = b.Fidelity,
            AoeMinTargets = op.AoeMinTargets ?? b.AoeMinTargets,
            St = Edit("st", b.St)!, Solo = Edit("solo", b.Solo), Ogcd = Edit("ogcd", b.Ogcd)!, SoloOgcd = Edit("soloOgcd", b.SoloOgcd),
            Aoe = Edit("aoe", b.Aoe)!,
        };
    }

    static SpecEntry Rewrite(string list, SpecEntry e, SpecOverlayOp op)
    {
        var when = e.When.ToList();
        foreach (var r in op.RewriteWhen.Where(r => r.List == list && r.Do == e.Do))
            when = when.Select(c => c == r.From ? r.To : c).ToList();
        foreach (var a in op.AddWhen.Where(a => a.List == list && a.Do == e.Do))
            foreach (var c in a.When) if (!when.Contains(c)) when.Add(c);
        return new SpecEntry { Do = e.Do, When = when, Basis = e.Basis, Action = e.Action, QuestLock = e.QuestLock };
    }
}

public sealed class SpecOverlayFile
{
    public int SchemaVersion { get; init; } = 1;
    public string Job { get; init; } = "";
    public string Rule { get; init; } = "";
    public string? Note { get; init; }
    public List<SpecOverlayOp> Ops { get; init; } = [];
}

public sealed class SpecOverlayOp
{
    public string Id { get; init; } = "";
    public int FromLevel { get; init; }
    public int ToLevel { get; init; }
    public int? AoeMinTargets { get; init; }
    public List<SpecOverlayRewrite> RewriteWhen { get; init; } = [];
    public List<SpecOverlayInsert> InsertAfter { get; init; } = [];
    public List<SpecOverlayAppend> Append { get; init; } = [];
    public List<SpecOverlayAddWhen> AddWhen { get; init; } = [];
    public string? Evidence { get; init; }
    public string? Label { get; init; }
}

public sealed class SpecOverlayRewrite
{
    public string List { get; init; } = "";
    public string Do { get; init; } = "";
    public string From { get; init; } = "";
    public string To { get; init; } = "";
}

public sealed class SpecOverlayAddWhen
{
    public string List { get; init; } = "";
    public string Do { get; init; } = "";
    public List<string> When { get; init; } = [];
}

public sealed class SpecOverlayInsert
{
    public string List { get; init; } = "";
    public string After { get; init; } = "";
    public List<string>? AfterWhen { get; init; }
    public SpecOverlayEntry Entry { get; init; } = new();
}

public sealed class SpecOverlayAppend
{
    public string List { get; init; } = "";
    public SpecOverlayEntry Entry { get; init; } = new();
}

public sealed class SpecOverlayEntry
{
    public string Do { get; init; } = "";
    public List<string> When { get; init; } = [];
    public string? Basis { get; init; }
    public int Action { get; init; }
    public int QuestLock { get; init; }
    public SpecEntry Copy() => new() { Do = Do, When = When.ToList(), Basis = Basis, Action = Action, QuestLock = QuestLock };
}
