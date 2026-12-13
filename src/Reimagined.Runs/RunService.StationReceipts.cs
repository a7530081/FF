using static Reimagined.Runs.StationObjectives;

namespace Reimagined.Runs;

// Only present on a host-configured station step. Its short prefix is replayed on each update.
public sealed record StationJournal(string Acceptance, Proof[] History);

public sealed partial class RunService
{
    public sealed record StationReceipt(string Owner, string Character, string Acceptance, Proof Evidence);
    private Func<Operation, int, StationReceipt?>? stationRead;

    // The trusted host maps the operation to its own confirmed receipt. No client-supplied proof.
    public void AttachStationReceipts(Func<Operation, int, StationReceipt?> read, bool enabled = false)
    {
        if (!enabled) return;
        if (stationRead != null) throw new InvalidOperationException("station receipts already attached");
        stationRead = read ?? throw new ArgumentNullException(nameof(read));
    }

    private static bool IsOreStation(QuestDef q) =>
        q.Id == 65843 && q.NextSeq(0) == 1 && q.NextSeq(1) == 255 &&
        q.Step(1) is { Type: "station-proof", Kills.Count: 0 } step &&
        step.TargetEobjPlacements.SetEquals([(2000268,3505674)]);

    public QuestOutcome QuestStationReceipt(Operation op, int questId)
    {
        const string kind = "station-receipt";
        if (questId != 65843 || stationRead?.Invoke(op,questId) is not { } receipt ||
            receipt.Owner != op.OwnerId || receipt.Character != op.CharacterId ||
            receipt.Evidence.Context is not { Quest: 65843, Sequence: 1, Zone: 141 })
            return Refuse(kind,questId,"missing-station-receipt");

        return store.Mutate(op,new {kind,op.CharacterId,questId,receipt},state =>
        {
            var career = Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log = LogOf(career);
            if (!log.Active.TryGetValue(questId,out var p) || p.Seq != 1 ||
                p.Station is not { History.Length: < 4 } journal ||
                journal.Acceptance != receipt.Acceptance || log.Completed.Contains(questId) ||
                QRules().Catalog.Find(questId) is not { } q || !IsOreStation(q))
                return Refuse(kind,questId,"station-not-current");

            Proof[] history = [..journal.History, receipt.Evidence];
            var result = Project(receipt.Evidence.Context,history,true);
            if (!result.Supported || !result.PlacedOre)
                return Refuse(kind,questId,"invalid-station-proof");

            // BH and item consumption remain unknown. Never infer a wave from an interaction.
            p.Station = journal with { History = history };
            p.Counters["UI8AL"] = result.AL;
            if (result.ThresholdReached) QuestRules.Advance(q,p);
            return new QuestOutcome(kind,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        });
    }
}
