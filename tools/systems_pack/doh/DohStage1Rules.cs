using System.Text.Json;

namespace Reimagined.Doh;

// E27 lane adapt-crafting-gathering: stage-1 rules for original-style crafting (製作) and gathering (採集), owner decision 2026-12-12:
// the client's own crafting / gathering UI drives the flow and the server answers; nothing is completed automatically.
// Switch OF_DOH=1 (read on every call, never cached), default off: every entry answers "doh-disabled" and changes nothing.
// Data: data/original-client/systems/doh-stage1/stage1.json (tools/systems_pack/doh/build_stage1.py, from installed TC sheets).
// Rule: a number the local sheets do not determine is never invented here. It comes from an IDohValues provider; the default provider
// (OpenValues) answers null for every such number, and the rule then refuses the step with "value-open:<name>" without changing state.
// ENGINEERING CHECKS ONLY: nothing here was run against the client; no packet is built here.

public static class DohSwitch
{
    public const string EnvName = "OF_DOH";
    public static bool On(Func<bool>? overrideOn = null) => overrideOn?.Invoke() ?? Environment.GetEnvironmentVariable(EnvName) == "1";
}

public sealed record DohClass(int ClassJob, string Abbr, string Name, string Role, int? CraftType, IReadOnlyList<string> CategoryNames);
public sealed record DohIngredient(int Item, int Amount);
public sealed record DohRecipe(int Id, int CraftType, int Result, int AmountResult, IReadOnlyList<DohIngredient> Ingredients, int ClassJobLevel,
    int Difficulty, int Quality, int Durability, int DifficultyFactor, int QualityFactor, int DurabilityFactor, int ConditionsFlag,
    int ProgressDivider, int QualityDivider, int ProgressModifier, int QualityModifier, bool CanHq, bool ExpRewarded, bool Gated)
{
    /// <summary>INFERRED (schema field names): window maxima = level-table value x recipe factor / 100, integer division.</summary>
    public int MaxProgress => Difficulty * DifficultyFactor / 100;
    public int MaxQuality => Quality * QualityFactor / 100;
    public int MaxDurability => Durability * DurabilityFactor / 100;
}
/// <summary>A CraftAction row (one row per class; PerClass maps the class abbreviation to that class's row id). Text values are MEASURED
/// tooltip numbers (效率 / 成功率); a value the tooltip encodes in a macro is absent and comes from the provider.</summary>
public sealed record DohCraftAction(int Id, string Name, int Level, int CpCost, IReadOnlyDictionary<string, int> PerClass, int? TextEfficiency,
    int? TextSuccess, int? TextRestoreDurability, bool TouchesQuality);
public sealed record DohGatherItem(int GatheringItem, int Item, int ItemLevel, bool Hidden);
public sealed record DohPoint(int Id, int Base, int Territory, string PlaceName, int Type, int Count, int SubCategory, int GatheringType,
    int BaseLevel, IReadOnlyList<int> BaseItems);
public sealed record DohGatherAction(int Id, string Name, int ClassJob, int Level, int GpCost, int? ChanceBonusPercent);
public sealed record DohRequirement(int Item, int Count, string Filter);
public sealed record DohQuest(int Id, string Name, string Class, string Kind, int Level, int? ClassJobParam, string CategoryName,
    IReadOnlyList<DohRequirement> Requirements);

/// <summary>Loader for stage1.json. Names and ids are verbatim from the file (which is verbatim from the TC sheets).</summary>
public sealed class DohData
{
    public const string RelativePath = "data/original-client/systems/doh-stage1/stage1.json";
    public required IReadOnlyDictionary<string, DohClass> Classes { get; init; }
    public required IReadOnlyDictionary<int, DohRecipe> Recipes { get; init; }
    public required IReadOnlyList<DohCraftAction> CraftActions { get; init; }
    public required IReadOnlyDictionary<int, DohPoint> Points { get; init; }
    public required IReadOnlyDictionary<int, DohGatherItem> GatherItems { get; init; }
    public required IReadOnlyList<DohGatherAction> GatherActions { get; init; }
    public required IReadOnlyDictionary<int, DohQuest> Quests { get; init; }
    public required IReadOnlyDictionary<int, string> ItemNames { get; init; }
    public required IReadOnlyDictionary<int, int> GatheringExp { get; init; }

    public static DohData Load(string path)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var root = doc.RootElement;
        static int I(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
        static int? NI(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : null;
        static string S(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? "" : "";
        var classes = new Dictionary<string, DohClass>(StringComparer.Ordinal);
        foreach (var c in root.GetProperty("classes").EnumerateArray())
            classes[S(c, "abbr")] = new DohClass(I(c, "classJob"), S(c, "abbr"), S(c, "name"), S(c, "role"), NI(c, "craftType"),
                c.GetProperty("ownCategories").EnumerateArray().Select(x => S(x, "name")).Distinct().ToList());
        var recipes = new Dictionary<int, DohRecipe>();
        foreach (var r in root.GetProperty("recipes").EnumerateArray())
        {
            var lv = r.GetProperty("level"); var f = r.GetProperty("factors");
            recipes[I(r, "recipe")] = new DohRecipe(I(r, "recipe"), I(r, "craftType"), I(r, "result"), I(r, "amountResult"),
                r.GetProperty("ingredients").EnumerateArray().Select(g => new DohIngredient(I(g, "item"), I(g, "amount"))).ToList(),
                I(lv, "classJobLevel"), I(lv, "difficulty"), I(lv, "quality"), I(lv, "durability"), I(f, "difficulty"), I(f, "quality"),
                I(f, "durability"), I(lv, "conditionsFlag"), I(lv, "progressDivider"), I(lv, "qualityDivider"), I(lv, "progressModifier"),
                I(lv, "qualityModifier"), r.GetProperty("canHq").GetBoolean(), r.GetProperty("expRewarded").GetBoolean(),
                r.GetProperty("gates").EnumerateObject().Any());
        }
        var actions = new List<DohCraftAction>();
        foreach (var a in root.GetProperty("craftActions").EnumerateArray())
        {
            var tv = a.GetProperty("textValues"); var desc = S(a, "descriptionText");
            var restore = System.Text.RegularExpressions.Regex.Match(desc, @"恢復(\d+)點耐久");
            actions.Add(new DohCraftAction(I(a, "craftAction"), S(a, "name"), I(a, "level"), I(a, "cpCost"),
                a.GetProperty("perClass").EnumerateObject().ToDictionary(p => p.Name, p => p.Value.GetInt32(), StringComparer.Ordinal),
                NI(tv, "效率"), NI(tv, "成功率"), restore.Success ? int.Parse(restore.Groups[1].Value) : null, desc.Contains("品質")));
        }
        var points = new Dictionary<int, DohPoint>();
        foreach (var p in root.GetProperty("points").EnumerateArray())
            points[I(p, "point")] = new DohPoint(I(p, "point"), I(p, "base"), I(p, "territory"), S(p, "placeNameText"), I(p, "type"), I(p, "count"),
                I(p, "subCategory"), I(p, "gatheringType"), I(p, "baseLevel"), p.GetProperty("baseItems").EnumerateArray().Select(x => x.GetInt32()).ToList());
        var gitems = new Dictionary<int, DohGatherItem>();
        foreach (var g in root.GetProperty("gather").EnumerateArray())
            foreach (var row in g.GetProperty("rows").EnumerateArray())
                gitems[I(row, "gatheringItem")] = new DohGatherItem(I(row, "gatheringItem"), I(g, "item"), I(row, "gatheringItemLevel"),
                    row.GetProperty("isHidden").GetBoolean());
        var gacts = new List<DohGatherAction>();
        foreach (var a in root.GetProperty("gatherActions").EnumerateArray())
        {
            var m = System.Text.RegularExpressions.Regex.Match(S(a, "descriptionText"), @"獲得率提高(\d+)%");
            gacts.Add(new DohGatherAction(I(a, "action"), S(a, "name"), I(a, "classJob"), I(a, "level"),
                I(a, "primaryCostType") == 7 ? I(a, "primaryCostValue") : 0, m.Success ? int.Parse(m.Groups[1].Value) : null));
        }
        var quests = new Dictionary<int, DohQuest>();
        foreach (var q in root.GetProperty("quests").EnumerateArray())
        {
            var cat = q.TryGetProperty("classJobCategory", out var ce) && ce.ValueKind == JsonValueKind.Object ? S(ce, "name") : "";
            quests[I(q, "quest")] = new DohQuest(I(q, "quest"), S(q, "name"), S(q, "class"), S(q, "kind"), I(q, "level"), NI(q, "classJobParam"), cat,
                q.GetProperty("requirements").EnumerateArray().Select(r => new DohRequirement(I(r, "item"), I(r, "count"), S(r, "filter"))).ToList());
        }
        var names = root.GetProperty("itemNames").EnumerateObject()
            .Where(p => p.Value.ValueKind == JsonValueKind.String).ToDictionary(p => int.Parse(p.Name), p => p.Value.GetString() ?? "");
        var gexp = root.GetProperty("gatheringExp").EnumerateObject().ToDictionary(p => int.Parse(p.Name), p => p.Value.GetInt32());
        return new DohData { Classes = classes, Recipes = recipes, CraftActions = actions, Points = points, GatherItems = gitems,
            GatherActions = gacts, Quests = quests, ItemNames = names, GatheringExp = gexp };
    }

    public DohCraftAction? CraftAction(string abbr, int classRowId) => CraftActions.FirstOrDefault(a => a.PerClass.TryGetValue(abbr, out var id) && id == classRowId);
}

/// <summary>The character's bag as the rules see it (adapter over ClientInventory is the integrator's hook). NQ and HQ are separate counts.</summary>
public interface IDohBag
{
    int Count(int item, bool hq);
    bool Remove(int item, int count, bool hq);
    bool CanAdd(int item, int count, bool hq);
    void Add(int item, int count, bool hq);
}

/// <summary>Crafter / gatherer attributes (製作精度 / 加工精度 / CP / 獲得力 / 鑑別力 / GP). Their source (gear BaseParam sums, base values per
/// level) is OPEN for DoH/DoL in this project; the caller passes them.</summary>
public sealed record DohStats(int Level, int Craftsmanship = 0, int Control = 0, int Cp = 0, int Gathering = 0, int Perception = 0, int Gp = 0);

/// <summary>Every number the local sheets do not determine. Null = OPEN: the rule refuses. See DESIGN.md section 4 for the sources to check.</summary>
public interface IDohValues
{
    int? BaseProgress(DohRecipe r, DohStats s);                // progress of a 100%-efficiency step (needs ProgressDivider/Modifier formula)
    int? BaseQuality(DohRecipe r, DohStats s);                 // quality of a 100%-efficiency step
    int? Efficiency(DohCraftAction a, int level);              // only when the tooltip value is macro-encoded (製作, 高速製作)
    int? DurabilityCost(DohCraftAction a);                     // tooltips at level <= 10 state no durability number
    int? HqPercent(int quality, int maxQuality);               // quality -> HQ chance table
    int? CraftExp(DohRecipe r, int level);                     // Recipe.ExpRewarded is only a flag
    IReadOnlyList<DohIngredient>? FailureLoss(DohRecipe r, bool cancelled);  // which materials a failed / cancelled synthesis consumes
    int? GatherAttempts(DohPoint p, DohStats s);               // node integrity
    int? GatherChance(DohGatherItem i, DohPoint p, DohStats s); // base 獲得率 in percent
    int? GatherYield(DohGatherItem i, DohStats s);             // items per successful attempt
    int? GatherExp(DohGatherItem i, DohStats s);               // GatheringExp row meaning is INFERRED
    int? NodeRespawnSeconds(DohPoint p);                       // time until a depleted point can be gathered again; null = never (stays depleted)
}

/// <summary>Default provider: everything OPEN.</summary>
public sealed class OpenValues : IDohValues
{
    public int? BaseProgress(DohRecipe r, DohStats s) => null;
    public int? BaseQuality(DohRecipe r, DohStats s) => null;
    public int? Efficiency(DohCraftAction a, int level) => null;
    public int? DurabilityCost(DohCraftAction a) => null;
    public int? HqPercent(int quality, int maxQuality) => null;
    public int? CraftExp(DohRecipe r, int level) => null;
    public IReadOnlyList<DohIngredient>? FailureLoss(DohRecipe r, bool cancelled) => null;
    public int? GatherAttempts(DohPoint p, DohStats s) => null;
    public int? GatherChance(DohGatherItem i, DohPoint p, DohStats s) => null;
    public int? GatherYield(DohGatherItem i, DohStats s) => null;
    public int? GatherExp(DohGatherItem i, DohStats s) => null;
    public int? NodeRespawnSeconds(DohPoint p) => null;
}

public enum SynthesisStatus { InProgress, Completed, Failed, Cancelled }
public enum SynthesisCondition { Normal }   // stage 1 (改編 IC-DOH-COND-1): conditions other than 通常 are not rolled; see DESIGN.md

public sealed class Synthesis
{
    public required string Abbr { get; init; }
    public required DohRecipe Recipe { get; init; }
    public required DohStats Stats { get; init; }
    public int Progress { get; internal set; }
    public int Quality { get; internal set; }
    public int Durability { get; internal set; }
    public int Cp { get; internal set; }
    public int Step { get; internal set; }
    public SynthesisCondition Condition { get; internal set; } = SynthesisCondition.Normal;
    public SynthesisStatus Status { get; internal set; } = SynthesisStatus.InProgress;
}

public sealed record DohResult(bool Ok, string? Reason, Synthesis? State = null, int? ItemGranted = null, int AmountGranted = 0, bool Hq = false,
    int? Exp = null, bool StepSucceeded = false, IReadOnlyList<string>? Notes = null)
{
    public static DohResult Refuse(string why, Synthesis? s = null) => new(false, why, s);
}

/// <summary>Original-style synthesis: Start validates the recipe against the sheet; Step resolves one action the client chose;
/// the synthesis completes at full progress and fails at zero durability. Materials are taken at completion (see TakeAt note).</summary>
public sealed class CraftingStage1(DohData data, IDohValues values, Func<int, int> roll, Func<bool>? switchOn = null)
{
    public DohResult Start(string abbr, DohStats stats, int recipeId, IDohBag bag)
    {
        if (!DohSwitch.On(switchOn)) return DohResult.Refuse("doh-disabled");
        if (!data.Classes.TryGetValue(abbr, out var c) || c.Role != "crafter" || c.CraftType is null) return DohResult.Refuse("not-a-crafter");
        if (!data.Recipes.TryGetValue(recipeId, out var r)) return DohResult.Refuse("unknown-recipe");
        if (r.CraftType != c.CraftType) return DohResult.Refuse("class");
        if (r.Gated) return DohResult.Refuse("gate-unverified");              // SecretRecipeBook / Quest / Required* columns: not modelled in stage 1
        if (stats.Level < r.ClassJobLevel) return DohResult.Refuse("level");  // IC-DOH-LEVEL-1: no above-level crafting until its rule is verified
        foreach (var g in r.Ingredients)
            if (bag.Count(g.Item, false) < g.Amount) return DohResult.Refuse("materials");   // stage 1 uses NQ materials only (HQ initial quality OPEN)
        if (!bag.CanAdd(r.Result, r.AmountResult, r.CanHq)) return DohResult.Refuse("bag-full");
        var s = new Synthesis { Abbr = abbr, Recipe = r, Stats = stats, Durability = r.MaxDurability, Cp = stats.Cp };
        return new DohResult(true, null, s);
    }

    /// <summary>One crafting action chosen in the client. <paramref name="classRowId"/> is the CraftAction row of this class (PerClass).</summary>
    public DohResult Step(Synthesis s, int classRowId, IDohBag bag)
    {
        if (!DohSwitch.On(switchOn)) return DohResult.Refuse("doh-disabled", s);
        if (s.Status != SynthesisStatus.InProgress) return DohResult.Refuse("not-in-progress", s);
        if (data.CraftAction(s.Abbr, classRowId) is not { } a) return DohResult.Refuse("unknown-action", s);
        if (s.Stats.Level < a.Level) return DohResult.Refuse("action-level", s);
        if (s.Cp < a.CpCost) return DohResult.Refuse("cp", s);
        // resolve every needed number first, so a refusal leaves the state unchanged
        if (a.TextRestoreDurability is { } restore)
        {
            s.Cp -= a.CpCost; s.Step++;
            s.Durability = Math.Min(s.Recipe.MaxDurability, s.Durability + restore);
            return new DohResult(true, null, s, StepSucceeded: true);
        }
        var eff = a.TextEfficiency ?? values.Efficiency(a, s.Stats.Level);
        if (eff is null) return DohResult.Refuse("value-open:efficiency", s);
        var dur = values.DurabilityCost(a);
        if (dur is null) return DohResult.Refuse("value-open:durability-cost", s);
        int? baseValue = a.TouchesQuality ? values.BaseQuality(s.Recipe, s.Stats) : values.BaseProgress(s.Recipe, s.Stats);
        if (baseValue is null) return DohResult.Refuse(a.TouchesQuality ? "value-open:base-quality" : "value-open:base-progress", s);
        var success = a.TextSuccess ?? 100;
        var hit = success >= 100 || roll(100) < success;
        s.Cp -= a.CpCost; s.Step++;
        s.Durability -= dur.Value;
        if (hit)
        {
            var gain = baseValue.Value * eff.Value / 100;   // INFERRED structure: efficiency scales the base value; integer floor
            if (a.TouchesQuality) s.Quality = Math.Min(s.Recipe.MaxQuality, s.Quality + gain);
            else s.Progress = Math.Min(s.Recipe.MaxProgress, s.Progress + gain);
        }
        if (s.Progress >= s.Recipe.MaxProgress) return Finish(s, bag, hit);
        if (s.Durability <= 0) return Fail(s, bag, false, hit);
        return new DohResult(true, null, s, StepSucceeded: hit);
    }

    public DohResult Cancel(Synthesis s, IDohBag bag)
    {
        if (!DohSwitch.On(switchOn)) return DohResult.Refuse("doh-disabled", s);
        if (s.Status != SynthesisStatus.InProgress) return DohResult.Refuse("not-in-progress", s);
        return Fail(s, bag, true, false);
    }

    private DohResult Finish(Synthesis s, IDohBag bag, bool hit)
    {
        var r = s.Recipe; var notes = new List<string>();
        var hq = false;
        if (r.CanHq && s.Quality > 0)
        {
            var pct = values.HqPercent(s.Quality, r.MaxQuality);
            if (pct is null) notes.Add("value-open:hq-percent (result NQ)");    // IC-DOH-HQ-1: no HQ until the table is verified
            else hq = roll(100) < pct.Value;
        }
        // verify every material before removing any, so a refusal never leaves a partial removal (REVIEW fix 2)
        foreach (var g in r.Ingredients)
            if (bag.Count(g.Item, false) < g.Amount) return DohResult.Refuse("materials-changed", s);
        foreach (var g in r.Ingredients)
            if (!bag.Remove(g.Item, g.Amount, false)) throw new InvalidOperationException("IDohBag.Remove failed after Count confirmed the amount");
        bag.Add(r.Result, r.AmountResult, hq);
        s.Status = SynthesisStatus.Completed;
        int? exp = r.ExpRewarded ? values.CraftExp(r, s.Stats.Level) : 0;
        if (exp is null) notes.Add("value-open:craft-exp");
        return new DohResult(true, null, s, r.Result, r.AmountResult, hq, exp, hit, notes);
    }

    private DohResult Fail(Synthesis s, IDohBag bag, bool cancelled, bool hit)
    {
        s.Status = cancelled ? SynthesisStatus.Cancelled : SynthesisStatus.Failed;
        var notes = new List<string>();
        var loss = values.FailureLoss(s.Recipe, cancelled);
        if (loss is null) notes.Add("value-open:failure-loss (改編 IC-DOH-LOSS-1: nothing taken)");
        else foreach (var g in loss) bag.Remove(g.Item, Math.Min(g.Amount, bag.Count(g.Item, false)), false);
        return new DohResult(true, null, s, StepSucceeded: hit, Notes: notes);
    }
}

/// <summary>Per-GatheringPoint state that outlives one visit (REVIEW fix 1): attempts left and when a depleted point comes back.
/// The integrator keeps one instance per character (or persists it); a fresh instance per Open would reset the node.</summary>
public sealed class DohNodeStates(Func<DateTimeOffset> now)
{
    private readonly Dictionary<int, (int AttemptsLeft, DateTimeOffset? RespawnAt)> byPoint = new();
    public DateTimeOffset Now => now();
    /// <summary>null = no state (fresh node); otherwise attempts left (0 = depleted).</summary>
    public int? AttemptsLeft(int pointId)
    {
        if (!byPoint.TryGetValue(pointId, out var st)) return null;
        if (st.AttemptsLeft == 0 && st.RespawnAt is { } at && now() >= at) { byPoint.Remove(pointId); return null; }
        return st.AttemptsLeft;
    }
    internal void Record(int pointId, int attemptsLeft, int? respawnSeconds) =>
        byPoint[pointId] = (attemptsLeft, attemptsLeft == 0 && respawnSeconds is { } sec ? now().AddSeconds(sec) : null);
}

public sealed class GatherVisit
{
    public required DohPoint Point { get; init; }
    public required string Abbr { get; init; }
    public required DohStats Stats { get; init; }
    public required IReadOnlyList<(int Slot, DohGatherItem Item)> Items { get; init; }
    public int AttemptsLeft { get; internal set; }
    public int Gp { get; internal set; }
    public int ChanceBonus { get; internal set; }
    public bool Closed { get; internal set; }
}

/// <summary>Original-style gathering at one GatheringPoint: Open validates the node and lists its items; Attempt resolves one gather of the
/// slot the client chose; GP actions add their tooltip bonus. MIN gathers GatheringType 0/1, BTN 2/3 (INFERRED from the type names).</summary>
public sealed class GatheringStage1(DohData data, IDohValues values, Func<int, int> roll, DohNodeStates nodes, Func<bool>? switchOn = null)
{
    public static readonly IReadOnlyDictionary<string, int[]> TypesOf = new Dictionary<string, int[]>(StringComparer.Ordinal)
    { ["MIN"] = [0, 1], ["BTN"] = [2, 3] };

    public (bool Ok, string? Reason, GatherVisit? Visit) Open(string abbr, DohStats stats, int pointId, int territory)
    {
        if (!DohSwitch.On(switchOn)) return (false, "doh-disabled", null);
        if (!TypesOf.TryGetValue(abbr, out var types)) return (false, "not-a-gatherer", null);
        if (!data.Points.TryGetValue(pointId, out var p)) return (false, "unknown-point", null);
        if (p.Territory != territory) return (false, "territory", null);
        if (!types.Contains(p.GatheringType)) return (false, "type", null);
        if (p.SubCategory != 0 || p.Type != 1) return (false, "special-node-unverified", null);
        var items = new List<(int, DohGatherItem)>();
        for (var slot = 0; slot < p.BaseItems.Count; slot++)
            if (p.BaseItems[slot] != 0 && data.GatherItems.TryGetValue(p.BaseItems[slot], out var gi) && !gi.Hidden) items.Add((slot, gi));
        // slots whose GatheringItem row is not in stage1.json (e.g. crystals of other levels) are not listed: data scope, not a rule
        var attempts = nodes.AttemptsLeft(p.Id) ?? values.GatherAttempts(p, stats);
        if (attempts is null) return (false, "value-open:attempts", null);
        if (attempts.Value <= 0) return (false, "node-depleted", null);   // respawn OPEN: NodeRespawnSeconds null keeps it depleted
        nodes.Record(p.Id, attempts.Value, null);   // a fresh node is recorded at once, so two open visits share one count
        return (true, null, new GatherVisit { Point = p, Abbr = abbr, Stats = stats, Items = items, AttemptsLeft = attempts.Value, Gp = stats.Gp });
    }

    public (bool Ok, string? Reason) UseAction(GatherVisit v, int actionId)
    {
        if (!DohSwitch.On(switchOn)) return (false, "doh-disabled");
        var cj = data.Classes.TryGetValue(v.Abbr, out var c) ? c.ClassJob : 0;
        if (data.GatherActions.FirstOrDefault(a => a.Id == actionId && a.ClassJob == cj) is not { } a) return (false, "unknown-action");
        if (v.Stats.Level < a.Level) return (false, "action-level");
        if (a.ChanceBonusPercent is null) return (false, "not-a-node-action");
        if (v.Gp < a.GpCost) return (false, "gp");
        v.Gp -= a.GpCost;
        v.ChanceBonus += a.ChanceBonusPercent.Value;   // INFERRED: bonuses add in percentage points
        return (true, null);
    }

    /// <summary>Ok = the attempt was resolved (an attempt was spent); Hit = the item was gathered. A miss is Ok=true, Hit=false, Reason=null
    /// (REVIEW fix 3). Ok=false always carries a refusal Reason and changes nothing.</summary>
    public (bool Ok, string? Reason, bool Hit, int Item, int Amount, int? Exp) Attempt(GatherVisit v, int slot, IDohBag bag)
    {
        if (!DohSwitch.On(switchOn)) return (false, "doh-disabled", false, 0, 0, null);
        // the point's count lives in DohNodeStates, not in the visit: a second visit of the same point cannot add attempts
        var left = nodes.AttemptsLeft(v.Point.Id) ?? 0;
        if (left < v.AttemptsLeft) v.AttemptsLeft = left;
        if (v.AttemptsLeft <= 0) v.Closed = true;
        if (v.Closed) return (false, "node-closed", false, 0, 0, null);
        var entry = v.Items.FirstOrDefault(x => x.Slot == slot);
        if (entry.Item is null) return (false, "slot", false, 0, 0, null);
        var chance = values.GatherChance(entry.Item, v.Point, v.Stats);
        if (chance is null) return (false, "value-open:chance", false, 0, 0, null);
        var yield = values.GatherYield(entry.Item, v.Stats);
        if (yield is null) return (false, "value-open:yield", false, 0, 0, null);
        if (!bag.CanAdd(entry.Item.Item, yield.Value, false)) return (false, "bag-full", false, 0, 0, null);
        var total = chance.Value > 1 ? Math.Min(100, chance.Value + v.ChanceBonus) : chance.Value;  // tooltip: 僅對獲得率高於1%的道具有效
        v.AttemptsLeft--;
        if (v.AttemptsLeft == 0) v.Closed = true;
        nodes.Record(v.Point.Id, v.AttemptsLeft, v.AttemptsLeft == 0 ? values.NodeRespawnSeconds(v.Point) : null);
        if (roll(100) >= total) return (true, null, false, entry.Item.Item, 0, 0);
        bag.Add(entry.Item.Item, yield.Value, false);
        return (true, null, true, entry.Item.Item, yield.Value, values.GatherExp(entry.Item, v.Stats));
    }
}

/// <summary>Inventory-item hand-over of a stage-1 class quest (the unserved "hand-over-inventory-item" capability of the doh-* lanes):
/// the requirement is the Lua GetTodoArgs pair (item, count, filter). Filter meaning INFERRED from the constant names: NQ_OR_HQ and
/// NQ_AND_HQ count both qualities, HQ counts HQ only. Take removes NQ first (implementation_choice IC-DOH-TAKE-1).</summary>
public static class DohHandOver
{
    public static int Have(IDohBag bag, DohRequirement r) => r.Filter.EndsWith("_HQ", StringComparison.Ordinal) && !r.Filter.Contains("NQ")
        ? bag.Count(r.Item, true) : bag.Count(r.Item, false) + bag.Count(r.Item, true);

    public static string? Check(DohData data, int questId, IDohBag bag, Func<bool>? switchOn = null)
    {
        if (!DohSwitch.On(switchOn)) return "doh-disabled";
        if (!data.Quests.TryGetValue(questId, out var q)) return "unknown-quest";
        if (q.Requirements.Count == 0) return "no-item-requirement";
        return q.Requirements.All(r => Have(bag, r) >= r.Count) ? null : "items";
    }

    public static string? Take(DohData data, int questId, IDohBag bag, Func<bool>? switchOn = null)
    {
        if (Check(data, questId, bag, switchOn) is { } why) return why;
        foreach (var r in data.Quests[questId].Requirements)
        {
            var hqOnly = r.Filter.EndsWith("_HQ", StringComparison.Ordinal) && !r.Filter.Contains("NQ");
            var fromNq = hqOnly ? 0 : Math.Min(r.Count, bag.Count(r.Item, false));
            if (fromNq > 0) bag.Remove(r.Item, fromNq, false);
            if (r.Count - fromNq > 0) bag.Remove(r.Item, r.Count - fromNq, true);
        }
        return null;
    }
}
