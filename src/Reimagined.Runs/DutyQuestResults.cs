using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Projects confirmed duty results onto the native quest step. The caller must already have
/// confirmed the session's victory; a death, withdrawal or attempt to enter is not a result.</summary>
public sealed class DutyQuestResults
{
    private sealed record Contract(int Territory, int Quest, int[] Sequences);
    private readonly Dictionary<(int Cfc, int Quest), Contract> contracts = [];

    public DutyQuestResults(string contractDirectory, bool? multiQuest = null)
    {
        bool enabled = multiQuest ?? Environment.GetEnvironmentVariable("OF_DUTY_MULTI_QUEST") == "1";
        foreach (var file in Directory.EnumerateFiles(contractDirectory, "*.json").Order(StringComparer.Ordinal))
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(file));
            var row = document.RootElement;
            int cfc = row.GetProperty("cfc").GetInt32();
            int territory = row.GetProperty("territory").GetInt32();
            int quest = row.GetProperty("quest").GetInt32();
            var sequences = row.GetProperty("clearSequence").EnumerateArray().Select(s => s.GetInt32()).ToArray();
            var confirmed = row.GetProperty("objectives").EnumerateArray()
                .Where(o => o.GetProperty("result").GetInt32() == 5010000
                    && o.GetProperty("territories").EnumerateArray().Select(t => t.GetInt32()).SequenceEqual([territory]))
                .Select(o => o.GetProperty("seq").GetInt32()).ToArray();
            if (cfc <= 0 || territory <= 0 || quest <= 0 || !confirmed.SequenceEqual(sequences)
                || sequences.Any(s => s is <= 0 or >= 255) || sequences.Distinct().Count() != sequences.Length)
                throw new InvalidDataException($"Invalid native result {file}");
            // Keep the original numbered contract active when extension contracts are disabled.
            if (!enabled && File.Exists(Path.Combine(contractDirectory, $"{cfc}.json"))
                && Path.GetFileName(file) != $"{cfc}.json") continue;
            contracts.Add((cfc, quest), new Contract(territory, quest, sequences));
        }
    }

    public List<(int QuestId, QuestEntry Entry)> Apply(QuestCatalog catalog, ClientQuestLog log,
        DutySession session, int observedTerritory) =>
        // Trusted callers already hold the session which produced the result.
        Apply(catalog, log, session, observedTerritory, session.Instance);

    public List<(int QuestId, QuestEntry Entry)> Apply(QuestCatalog catalog, ClientQuestLog log,
        DutySession session, int observedTerritory, int observedInstance)
    {
        var duty = session.Duty;
        if (observedInstance <= 0 || session.Instance != observedInstance
            || session.Phase != DutyPhase.Cleared || duty.Territory != observedTerritory) return [];
        var projected = new List<QuestDef>();
        foreach (var (id, progress) in log.Active)
        {
            if (!contracts.TryGetValue((duty.Cfc, id), out var match) || match.Territory != observedTerritory
                || !match.Sequences.Contains(progress.Seq) || catalog.Find(id) is not { } quest
                || !quest.InstanceCfcIds.Contains(duty.Cfc) || quest.Step(progress.Seq) is not { } source
                || (source.DutyClearCfcId is int specified && specified != duty.Cfc)
                || (id == 66897 && (source.Type != "instance-entry" || duty.TotalPlayers != 8))) continue;
            projected.Add(quest with { Steps = quest.Steps.Select(step => step.Seq == progress.Seq
                ? step with { Type = "instance-entry", DutyClearCfcId = duty.Cfc } : step).ToList() });
        }
        if (projected.Count == 0) return [];
        var isolated = new QuestCatalog(projected, new Dictionary<int, HashSet<int>>());
        return new QuestRules(isolated).ProjectDutyClear(log, duty.Cfc, observedTerritory);
    }
}
