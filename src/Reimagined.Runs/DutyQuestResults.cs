using System.Text.Json;

namespace Reimagined.Runs;

public sealed record DutyReturnReceipt(int Quest, int Cfc, int Instance, int Territory, int Sequence, int Destination);

/// <summary>Projects confirmed duty results onto the native quest step. The caller must already have
/// confirmed the session's victory; a death, withdrawal or attempt to enter is not a result.</summary>
public sealed class DutyQuestResults
{
    private sealed record Contract(int Territory, int Quest, int[] Sequences, int ReturnTo, int PartySize);
    // Only these reviewed routes interpret the next instance-entry row as a return.
    // In 65905 an earlier 5020000 is not the arrival following the victory.
    private sealed record Route(int Cfc, int Zone, int Clear, int Destination, int PartySize);
    private static readonly Dictionary<int,Route> Returns = new()
    {
        [66726]=new(66,1067,7,152,8), [69421]=new(77,374,5,152,8),
        [65611]=new(27,1062,4,155,4), [65620]=new(79,377,4,155,8),
        [65902]=new(32,1063,3,156,4), [65905]=new(84,426,3,351,8)
    };

    internal static bool AllowsProjection(QuestDef q,int seq,int cfc,int? zone) =>
        // A bare CFC, including the public legacy completion API, must not
        // advance a batch route or consume its pending return.
        !q.BatchRoute && (!Returns.TryGetValue(q.Id,out var r) ||
        (r.Cfc==cfc && r.Zone==zone && r.Clear==seq && q.Step(seq)?.DutyClearCfcId==cfc &&
         ValidReturn(q,seq+1,cfc)));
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
            int returnTo = 0, partySize = 0;
            if (quest==66897 && cfc==72 && territory==281 && sequences is [1] &&
                row.GetProperty("objectives").GetArrayLength()==1 &&
                row.GetProperty("objectives")[0].TryGetProperty("acceptsClear",out var clear) &&
                clear.ValueKind==JsonValueKind.True && row.TryGetProperty("partySize",out var members) &&
                members.ValueKind==JsonValueKind.Number && members.TryGetInt32(out var count) && count==8 &&
                row.TryGetProperty("sourceInstruction",out var instruction) &&
                instruction.ValueKind==JsonValueKind.String && instruction.GetString()=="INSTANCEDUNGEON0")
                partySize=8; // 5010000 only: no separate return objective in this contract.
            if (Returns.TryGetValue(quest,out var route))
            {
                var objectives = row.GetProperty("objectives").EnumerateArray().ToArray();
                var returns = objectives.Where(o => o.GetProperty("seq").GetInt32()==route.Clear+1).ToArray();
                // 65905 has two 5020000 rows. Only the second can consume a duty receipt.
                if (quest==65905)
                {
                    var first=objectives.Where(o=>o.GetProperty("seq").GetInt32()==2).ToArray();
                    if (objectives.Length!=3 || first.Length!=1 || first[0].GetProperty("result").GetInt32()!=5020000 ||
                        first[0].GetProperty("acceptsClear").GetBoolean() ||
                        !first[0].GetProperty("territories").EnumerateArray().Select(t=>t.GetInt32()).SequenceEqual([351]))
                        throw new InvalidDataException($"Invalid pre-duty arrival {file}");
                }
                if (route.Cfc!=cfc || route.Zone!=territory || !sequences.SequenceEqual([route.Clear])
                    || row.GetProperty("partySize").GetInt32()!=route.PartySize
                    || !objectives.Single(o=>o.GetProperty("seq").GetInt32()==route.Clear).GetProperty("acceptsClear").GetBoolean()
                    || returns.Length!=1 || returns[0].GetProperty("result").GetInt32()!=5020000
                    || returns[0].GetProperty("acceptsClear").GetBoolean()
                    || !returns[0].GetProperty("territories").EnumerateArray().Select(t=>t.GetInt32()).SequenceEqual([route.Destination]))
                    throw new InvalidDataException($"Invalid native return {file}");
                returnTo = route.Destination;
                partySize = route.PartySize;
            }
            contracts.Add((cfc, quest), new Contract(territory, quest, sequences, returnTo, partySize));
        }
    }

    internal bool HasLeviathanRoute => contracts.GetValueOrDefault((72,66897)) is
        { Territory:281,Quest:66897,Sequences:[1],PartySize:8,ReturnTo:0 };

    // Check the exact result contract before offering or registering a trial duty.
    internal bool HasOfflineRoute(int quest,int cfc,int territory,int sequence,int size) =>
        contracts.TryGetValue((cfc,quest),out var match) && match.Territory==territory &&
        match.Sequences is [var clear] && clear==sequence && match.PartySize==size && match.ReturnTo>0;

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
                || (id == 66897 && (source.Type != "instance-entry" || duty.TotalPlayers != 8))
                || (match.ReturnTo!=0 && (source.Type!="instance-entry" || duty.TotalPlayers!=match.PartySize))
                || (match.ReturnTo!=0 && !ValidReturn(quest,progress.Seq+1,duty.Cfc))) continue;
            if (id is 69421 or 66897 && (duty.UnlockQuest!=id || !session.HasFullParty() || progress.PendingDutyReturn!=null)) continue;
            if (id==66897 && (!quest.OfflineLeviathan || progress.LeviathanRoute) &&
                (!HasLeviathanRoute || !QuestRules.LeviathanDutyReady(quest) || !progress.LeviathanRoute ||
                 progress.LeviathanCleared || progress.LeviathanReturned || progress.LeviathanInstance!=observedInstance ||
                 progress.LeviathanRegistration!=session.LeviathanRegistration ||
                 !session.LeviathanPartyCurrent || !session.LeviathanFieldCleared)) continue;
            if (id==66726 && (!quest.OfflineMoogle || progress.MoogleRoute) &&
                (!QuestRules.MoogleDutyReady(quest) || !progress.MoogleRoute || progress.MoogleReturned ||
                 !session.MoogleFieldCleared || !session.MooglePartyCurrent || progress.PendingDutyReturn!=null ||
                 progress.MoogleRegistration!=session.MoogleRegistration || progress.MoogleInstance!=observedInstance)) continue;
            if (quest is {Id:69421,IsTrial:true} && (!QuestRules.ThunderReady(quest) || !progress.ThunderArrived ||
                session.ThunderRegistration==null || progress.ThunderRegistration!=session.ThunderRegistration ||
                progress.ThunderInstance!=observedInstance || progress.ThunderReturned || session.Launch.Territory!=152)) continue;
            if (quest is {Id:65905,IsTrial:true} && (!QuestRules.RiftReady(quest) || !progress.RiftArrived ||
                session.RiftRegistration==null || progress.RiftRegistration!=session.RiftRegistration ||
                progress.RiftInstance!=observedInstance || progress.RiftReturned || progress.PendingDutyReturn!=null ||
                duty.UnlockQuest!=id || session.Launch.Territory!=351 || !session.HasFullParty())) continue;
            if (quest is {Id:65902,IsTrial:true} && (!QuestRules.TowerReady(quest) ||
                session.TowerRegistration==null || progress.TowerRegistration!=session.TowerRegistration ||
                progress.TowerInstance!=observedInstance || progress.TowerReturned || progress.PendingDutyReturn!=null ||
                duty.UnlockQuest!=id || !session.HasFullParty())) continue;
            projected.Add(quest with { Steps = quest.Steps.Select(step => step.Seq == progress.Seq
                ? step with { Type = "instance-entry", DutyClearCfcId = duty.Cfc } : step).ToList() });
        }
        if (projected.Count == 0) return [];
        var isolated = new QuestCatalog(projected, new Dictionary<int, HashSet<int>>());
        var moved = new QuestRules(isolated).ProjectDutyClear(log, duty.Cfc, observedTerritory);
        foreach (var (id,entry) in moved)
            if (contracts[(duty.Cfc,id)].ReturnTo is >0 and var destination)
                log.Active[id].PendingDutyReturn = new(id,duty.Cfc,observedInstance,observedTerritory,entry.Seq,destination);
        return moved;
    }

    private static bool ValidReturn(QuestDef quest, int seq, int cfc) =>
        quest.InstanceCfcIds.SequenceEqual([cfc]) && quest.NextSeq(seq-1)==seq &&
        quest.Step(seq) is {Type:"instance-entry",DutyClearCfcId:null} &&
        quest.Step(255)?.Type=="report" &&
        (quest.Id==65902
            ? quest.NextSeq(seq)==5 && quest.Step(5) is {Type:"talk",TargetNpcs:[1010881]} &&
              quest.NextSeq(5)==6 && quest.Step(6) is {Type:"talk",TargetNpcs:[1010857]} && quest.NextSeq(6)==255
            : quest.NextSeq(seq)==255);

    // Trusted server observations only. Leaving a duty does not in itself prove arrival.
    public QuestEntry? ArrivedAfterDuty(QuestCatalog catalog, ClientQuestLog log, int questId,
        int departedInstance, int observedTerritory)
    {
        if (departedInstance<=0 || !log.Active.TryGetValue(questId,out var p) ||
            p.PendingDutyReturn is not {} r || r.Quest!=questId || r.Instance!=departedInstance ||
            r.Sequence!=p.Seq || r.Destination!=observedTerritory ||
            !contracts.TryGetValue((r.Cfc,questId),out var match) || match.ReturnTo<=0 ||
            match.ReturnTo!=observedTerritory || match.Territory!=r.Territory ||
            !match.Sequences.Contains(p.Seq-1) || catalog.Find(questId) is not {} q ||
            !ValidReturn(q,p.Seq,r.Cfc)) return null;
        if (questId==66726 && (!q.OfflineMoogle || p.MoogleRoute) &&
            (!QuestRules.MoogleDutyReady(q) || !p.MoogleRoute || p.MoogleRegistration==null ||
             p.MoogleInstance!=departedInstance || p.MoogleReturned)) return null;
        if (q is {Id:69421,IsTrial:true} && (!QuestRules.ThunderReady(q) || !p.ThunderArrived ||
            p.ThunderRegistration==null || p.ThunderInstance!=departedInstance || p.ThunderReturned)) return null;
        if (q is {Id:65905,IsTrial:true} && (!QuestRules.RiftReady(q) || !p.RiftArrived ||
            p.RiftRegistration==null || p.RiftInstance!=departedInstance || p.RiftReturned)) return null;
        if (q is {Id:65902,IsTrial:true} && (!QuestRules.TowerReady(q) || p.TowerRegistration==null ||
            p.TowerInstance!=departedInstance || p.TowerReturned)) return null;
        QuestRules.Advance(q,p);
        return QuestRules.View(questId,p);
    }
}
