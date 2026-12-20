using System.Text.Json;

namespace Reimagined.Runs;

public sealed partial class QuestCatalog
{
    // Explicit simulator entry only. Never use a character save or a live profile here.
    // Each row is projected through the same reader as the host, including companion tables.
    public static QuestCatalog LoadOfflineContinuation(string projectRoot)
    {
        string folder = Path.Combine(Path.GetFullPath(projectRoot), "data/original-client/quests");
        string original = Path.Combine(folder, "playable.json");
        var baseline = Load(original);
        var rows = new List<JsonElement>();
        var bindings = new List<(int Id, int Previous, int Last, int[] Duties, int[] Battles)>();
        void Add(string file, int id, int previous, int last, int[] duties, int[] battles)
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(folder, file)));
            var root = doc.RootElement;
            var row = root.TryGetProperty("quests", out var list)
                ? list.EnumerateArray().Single(r => r.GetProperty("questId").GetInt32() == id)
                : root;
            if (row.GetProperty("questId").GetInt32() != id || baseline.Find(id) != null)
                throw new InvalidDataException($"Conflicting offline source {id}");
            rows.Add(row.Clone());
            bindings.Add((id, previous, last, duties, battles));
        }

        Add(Path.Combine(Path.GetFullPath(projectRoot), "work/codex/takeover3/arr-city-rules/70057-isolated.json"),
            70057, 66058, 4, [], [5060]);
        Add("e27-gap-data-1/66726.json", 66726, 66725, 8, [66], []);
        Add("e27-gap-cap-2/66897.json", 66897, 66896, 1, [72], []);
        Add("definitions-e25d.json", 69421, 66984, 6, [77], []);
        Add("e27-gap-data-4/66992.json", 66992, 66989, 2, [], [89]);
        Add("trial/65611.json", 65611, 65610, 5, [27], []);
        Add("trial/65620.json", 65620, 65618, 5, [79], []);
        Add("trial/65624.json", 65624, 65623, 3, [], [101]);
        Add("trial/65899.json", 65899, 65625, 1, [59,60,61], []);

        var loaded = LoadCore(original, null, original, JsonSerializer.SerializeToUtf8Bytes(new { quests = rows }));
        var trials = new List<QuestDef>();
        foreach (var b in bindings)
        {
            if (loaded.Find(b.Id) is not { } q || !q.Previous.SequenceEqual([b.Previous]) ||
                !q.Steps.Select(s => s.Seq).SequenceEqual(Enumerable.Range(0,b.Last+1).Append(255)) ||
                !q.InstanceCfcIds.SequenceEqual(b.Duties) || !q.QuestBattleIds.SequenceEqual(b.Battles) ||
                q.Step(0)?.Type != "accept" || q.Step(255)?.Type != "report")
                throw new InvalidDataException($"Unexpected offline contract {b.Id}");
            if (q.Id==66897) q=q with {OfflineLeviathan=true};
            if (q.Id==66726)
            {
                if (q.Step(3) is not {TargetNpcs:[1008276]} || q.Step(4) is not {} step ||
                    !step.TargetEobjPlacements.Contains((2003347,4550125)))
                    throw new InvalidDataException("Escort binding changed");
                q=q with {OfflineMoogle=true,Steps=q.Steps.Select(s=>s.Seq switch {
                    3=>s with {Type="talk",Kills=[]}, 4=>s with {Type="escort",Kills=[]}, _=>s
                }).ToList()};
            }
            trials.Add(q with { IsTrial = true });
        }
        return baseline.WithIsolatedTrials(trials);
    }
}
