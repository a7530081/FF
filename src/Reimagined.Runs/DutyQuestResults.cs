using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Projects confirmed duty results onto the native quest step. The caller must already have
/// confirmed the session's victory; a death, withdrawal or attempt to enter is not a result.</summary>
public sealed class DutyQuestResults
{
    private sealed record Contract(int Territory, int Quest, int[] Sequences);
    private readonly Dictionary<int, Contract> contracts = [];

    public DutyQuestResults(string contractDirectory)
    {
        foreach (var file in Directory.EnumerateFiles(contractDirectory, "*.json"))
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
            contracts.Add(cfc, new Contract(territory, quest, sequences));
        }
    }

    public List<(int QuestId, QuestEntry Entry)> Apply(QuestCatalog catalog, ClientQuestLog log,
        DutySession session, int observedTerritory)
    {
        var duty = session.Duty;
        if (session.Phase != DutyPhase.Cleared || duty.Territory != observedTerritory
            || !contracts.TryGetValue(duty.Cfc, out var match) || match.Territory != observedTerritory
            || !log.Active.TryGetValue(match.Quest, out var progress) || !match.Sequences.Contains(progress.Seq)
            || catalog.Find(match.Quest) is not { } quest || !quest.InstanceCfcIds.Contains(duty.Cfc))
            return [];
        var projected = quest with { Steps = quest.Steps.Select(step => step.Seq == progress.Seq
            ? step with { Type = "instance-entry", DutyClearCfcId = duty.Cfc } : step).ToList() };
        var isolated = new QuestCatalog([projected], new Dictionary<int, HashSet<int>>());
        return new QuestRules(isolated).DutyCleared(log, duty.Cfc);
    }
}
