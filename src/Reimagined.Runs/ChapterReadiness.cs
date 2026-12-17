using System.Security.Cryptography;
using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Read-only evidence. No player, inventory, location, counters or grant operations.</summary>
public sealed record ChapterCheck(int Quest, string Version, string Status, bool Registered, string[] Reasons,
    int[] MissingPrerequisites, bool AnyPrerequisite, int[] MissingZones, int[] DutyReferences,
    int[] RequiredDuties, int[] MissingDuties, int[] Battles);

public sealed record ChapterSummary(string Version, int Total, int Registered, int Completed, int Active, int Checkable,
    int MissingRegistration, int MissingPrerequisite, int MissingScene, int MissingZone, int NeedsDuty,
    int MissingDuty, ChapterCheck? Next);

public sealed record ChapterOverview(int Total, int Registered, int Completed, int Active, int Checkable,
    ChapterSummary[] Chapters);

/// <summary>
/// A diagnostic view over the actual quest registry and an already authorized server snapshot.
/// Presence in a chapter, eligibility for review and an observed clear are independent facts.
/// No read of a player file, no write to a quest log and no gameplay action is performed here.
/// </summary>
public sealed class ChapterReadiness
{
    public const string IndexHash = "cd45a78741a100a70ab1521637a9dcfcec4beaa50f6c2845802ed81f9b873a9b";
    private static readonly string[] Versions = ["2.0", "2.x", "3.x", "4.x", "5.x", "6.x", "7.0-7.3"];
    private static readonly int[] Sizes = [218, 80, 138, 162, 157, 155, 125];

    // The six alternative groups in the pinned chain. They identify choices,
    // never extra completions. An any-join alone does not imply exclusivity.
    private static readonly int[][] Choices = [
        [65644,65645], [65621,65659,65660], [66104,66105,66106],
        [66209,66210], [66216,66217,66218], [66219,66220,66221]
    ];
    private static readonly Dictionary<int, int[]> Alternatives = Choices
        .SelectMany(group => group.Select(id => (id, siblings: group.Where(i => i != id).ToArray())))
        .ToDictionary(x => x.id, x => x.siblings);

    private sealed record Row(int Id, int Version, int Branch, int Level, int Issuer, bool Any,
        int[] Previous, bool Scene, int[] Zones, int[] References, int[] Linked, int[] Battles);

    private readonly QuestCatalog catalog;
    private readonly QuestRules rules;
    private readonly Func<int, bool> hasZone;
    private readonly Func<int, bool> hasDuty;
    private readonly Row[][] chapters;
    private readonly Dictionary<int, Row> byId;

    private ChapterReadiness(Row[] data, QuestCatalog catalog, Func<int, bool> hasZone, Func<int, bool> hasDuty)
    {
        this.catalog = catalog;
        this.hasZone = hasZone;
        this.hasDuty = hasDuty;
        rules = new QuestRules(catalog);
        chapters = Sizes.Select((_, i) => data.Where(r => r.Version == i).ToArray()).ToArray();
        byId = data.ToDictionary(r => r.Id);
    }

    private static void Need(bool condition)
    {
        if (!condition) throw new InvalidDataException("Invalid chapter index or snapshot");
    }

    public static ChapterReadiness Load(string project, QuestCatalog catalog, Func<int, bool> hasZone,
        Func<int, bool> hasDuty)
    {
        ArgumentNullException.ThrowIfNull(catalog);
        ArgumentNullException.ThrowIfNull(hasZone);
        ArgumentNullException.ThrowIfNull(hasDuty);
        var path = Path.Combine(project, "work", "codex", "integration", "chapters", "index.json");
        var info = new FileInfo(path);
        Need(info.Exists && info.Length is > 0 and < 256_000 && info.LinkTarget == null);
        var raw = File.ReadAllText(path).Replace("\r\n", "\n", StringComparison.Ordinal);
        var bytes = System.Text.Encoding.UTF8.GetBytes(raw);
        Need(Convert.ToHexString(SHA256.HashData(bytes)).Equals(IndexHash, StringComparison.OrdinalIgnoreCase));
        using var doc = JsonDocument.Parse(bytes);
        var top = doc.RootElement;
        Need(top.GetProperty("schema").GetInt32() == 1 && top.GetProperty("sources").GetInt32() == 129);
        var data = new List<Row>();
        var seen = new HashSet<int>();
        foreach (var item in top.GetProperty("rows").EnumerateArray())
        {
            int I(string key) => item.GetProperty(key).GetInt32();
            int[] A(string key) => item.GetProperty(key).EnumerateArray().Select(n => n.GetInt32()).ToArray();
            var row = new Row(I("id"), I("v"), I("branch"), I("level"), I("issuer"), I("any") == 1,
                A("prev"), I("scene") == 1, A("zones"), A("duties"), A("linked"), A("battles"));
            Need(row.Version >= 0 && row.Version < Sizes.Length && row.Level is >= 1 and <= 100 &&
                row.Previous.All(seen.Contains) && seen.Add(row.Id) && row.Zones.Contains(row.Issuer) &&
                row.Linked.All(id => row.References.Contains(id)));
            data.Add(row);
        }
        Need(data.Count == 1035 && Sizes.Select((size, v) => data.Count(r => r.Version == v) == size).All(ok => ok));
        return new ChapterReadiness(data.ToArray(), catalog, hasZone, hasDuty);
    }

    private sealed class Observation
    {
        public readonly ClientQuestLog Log = new();
        public readonly int Branch;
        public readonly int Original;
        public readonly string Job;
        public readonly int Level;
        public readonly bool KnownJob;
        public readonly Dictionary<int,bool> DutyStatus = [];
        public readonly Dictionary<int,bool> ZoneStatus = [];

        public readonly HashSet<int> Earlier = [];

        public Observation(QuestSnapshot snapshot, string original, Dictionary<int, Row> byId)
        {
            ArgumentNullException.ThrowIfNull(snapshot);
            ArgumentNullException.ThrowIfNull(original);
            Branch = original switch
            {
                "GLA" or "THM" or "PGL" => 1, "ARC" or "CNJ" or "LNC" => 2, "MRD" or "ACN" => 3, _ => -1
            };
            Original = QuestCatalog.ClassJobIds.GetValueOrDefault(original);
            Job = snapshot.Job;
            Level = snapshot.Level;
            KnownJob = Branch != -1 && Original != 0 && snapshot.JobId > 0 &&
                QuestCatalog.ClassJobIds.GetValueOrDefault(Job) == snapshot.JobId;
            Need(Level is >= 1 and <= 100 && snapshot.Active.Count <= ClientQuestLog.Slots);
            foreach (var id in snapshot.Completed) Need(id > 0 && Log.Completed.Add(id));
            var slots = new HashSet<int>();
            foreach (var a in snapshot.Active)
            {
                Need(a.Quest > 0 && !Log.Completed.Contains(a.Quest) && a.Slot is >= 0 and < ClientQuestLog.Slots &&
                    slots.Add(a.Slot) && a.Seq is >= 0 and <= 255);
                // AcceptBlock consults occupied slots, quest IDs and the completion set.
                Need(Log.Active.TryAdd(a.Quest, new QuestProgress { Slot = a.Slot, Seq = a.Seq }));
            }
            // A successor already in the log takes precedence over old skipped branches.
            // Earlier nodes remain uncredited. An inconsistent chain is reported, not repaired.
            var pending = new Stack<int>(Log.Completed.Concat(Log.Active.Keys));
            while (pending.TryPop(out int id))
                if (byId.TryGetValue(id, out var row))
                    foreach (int prior in row.Previous)
                        if (Earlier.Add(prior)) pending.Push(prior);
        }
    }

    private static bool Seen(Dictionary<int, bool> cache, Func<int,bool> read, int key)
    {
        if (!cache.TryGetValue(key, out var present)) cache[key] = present = read(key);
        return present;
    }

    private ChapterCheck Check(Row row, Observation view)
    {
        var q = catalog.Find(row.Id);
        bool done = view.Log.Completed.Contains(row.Id);
        bool active = view.Log.Active.TryGetValue(row.Id, out var progress);
        var reasons = new List<string>();
        bool Done(int id) => view.Log.Completed.Contains(id) ||
            (catalog.Aliases.TryGetValue(id, out var aliases) && aliases.Any(view.Log.Completed.Contains));
        var missing = row.Previous.Where(id => !Done(id)).ToArray();
        if (row.Any && missing.Length != row.Previous.Length) missing = [];
        var zones = row.Zones.Where(id => !Seen(view.ZoneStatus, hasZone, id)).ToArray();
        // A sheet reference may mention another duty. Do not turn it into an entry or victory condition.
        var required = row.Linked.ToArray();
        var registeredDuties = q?.Steps.Select(s => s.DutyClearCfcId.GetValueOrDefault())
            .Where(id => id > 0).Distinct().ToArray() ?? [];
        var blockedDuties = required.Where(id => !Seen(view.DutyStatus, hasDuty, id)).ToArray();
        if (q == null) reasons.Add("not-registered");
        if (!row.Scene) reasons.Add("scene-missing");
        if (zones.Length != 0) reasons.Add("zone-missing");
        if (blockedDuties.Length != 0) reasons.Add("duty-unavailable");
        if (row.References.Length > 0 && required.Length == 0) reasons.Add("duty-reference-only");
        if (missing.Length != 0) reasons.Add("prerequisite");
        if (!view.KnownJob) reasons.Add("job-unknown");
        if (row.Branch != 0 && row.Branch != view.Branch) reasons.Add("other-origin");
        if (!done && !active && Alternatives.TryGetValue(row.Id, out var other) &&
            other.Any(id => view.Log.Completed.Contains(id) || view.Log.Active.ContainsKey(id)))
            reasons.Add("other-choice");
        if (!done && !active && view.Earlier.Contains(row.Id)) reasons.Add("prior-uncredited");
        if (view.Level < row.Level) reasons.Add("level");
        if (q != null)
        {
            if (q.Level != row.Level || q.PreviousJoin != (row.Any ? "any" : "all") ||
                !q.Previous.SequenceEqual(row.Previous) || q.IssuerTerritory > 0 && q.IssuerTerritory != row.Issuer ||
                !registeredDuties.All(id => required.Contains(id)) ||
                !q.InstanceCfcIds.All(id => row.References.Contains(id)) || !q.QuestBattleIds.All(id => row.Battles.Contains(id)))
                reasons.Add("definition-mismatch");
            if (q.Steps.Count == 0 || (progress != null && q.Step(progress.Seq) == null))
                reasons.Add("step-unavailable");
            if (row.Battles.Length != 0 && !catalog.ServedFor(q, "quest-battle")) reasons.Add("battle-unavailable");
            if (q.Capabilities.Any(c => !catalog.ServedFor(q, c))) reasons.Add("capability-unavailable");
            if (q.Capabilities.Contains("hand-over") && Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER") != "1")
                reasons.Add("hand-over-disabled");
            if (q.Capabilities.Contains("cutscene") && Environment.GetEnvironmentVariable("OF_SCENES_NEW") != "1")
                reasons.Add("scene-disabled");
            if (!active && !done)
            {
                if (!QuestRules.ClassAllows(q, view.Job, view.Original)) reasons.Add("class");
                if (rules.AcceptBlock(view.Log, q, view.Job, view.Level, view.Original) is { } why &&
                    !reasons.Contains(why)) reasons.Add(why);
            }
        }
        var status = done ? "completed" : active ? "active" : reasons.Count == 0 ? "checkable" : "blocked";
        return new ChapterCheck(row.Id, Versions[row.Version], status, q != null, reasons.ToArray(), missing,
            row.Any, zones, row.References.ToArray(), required, blockedDuties, row.Battles.ToArray());
    }

    public ChapterCheck? Explain(QuestSnapshot snapshot, string originalClass, int questId) =>
        byId.TryGetValue(questId, out var row) ? Check(row, new Observation(snapshot, originalClass, byId)) : null;

    public ChapterOverview Inspect(QuestSnapshot snapshot, string originalClass)
    {
        var view = new Observation(snapshot, originalClass, byId);
        var summaries = new List<ChapterSummary>();
        for (int i = 0; i < chapters.Length; i++)
        {
            int registered = 0, completed = 0, active = 0, checkable = 0, missingPrev = 0,
                missingScene = 0, missingZone = 0, needsDuty = 0, missingDuty = 0;
            ChapterCheck? next = null;
            int best = int.MaxValue;
            foreach (var row in chapters[i])
            {
                var check = Check(row, view);
                if (check.Registered) registered++;
                if (check.Status == "completed") completed++;
                if (check.Status == "active") active++;
                if (check.Status == "checkable") checkable++;
                if (check.MissingPrerequisites.Length != 0) missingPrev++;
                if (!row.Scene) missingScene++;
                if (check.MissingZones.Length != 0) missingZone++;
                if (check.RequiredDuties.Length != 0) needsDuty++;
                if (check.MissingDuties.Length != 0) missingDuty++;
                if (check.Status == "completed" || check.Status != "active" && check.Reasons.Any(x =>
                    x is "other-origin" or "other-choice" or "prior-uncredited" or
                    "company-quest-locked" or "class" or "unlock-route-exclusive")) continue;
                int rank = check.Status == "active" ? 0 : check.Status == "checkable" ? 1 :
                    check.MissingPrerequisites.Length == 0 ? 2 : 3;
                if (rank < best) { next = check; best = rank; }
            }
            summaries.Add(new ChapterSummary(Versions[i], chapters[i].Length, registered, completed, active, checkable,
                chapters[i].Length - registered, missingPrev, missingScene, missingZone, needsDuty, missingDuty, next));
        }
        return new ChapterOverview(byId.Count, summaries.Sum(s => s.Registered), summaries.Sum(s => s.Completed),
            summaries.Sum(s => s.Active), summaries.Sum(s => s.Checkable), summaries.ToArray());
    }
}
