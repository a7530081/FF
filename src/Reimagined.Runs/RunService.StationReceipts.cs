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

    private static bool IsReceiptStation(QuestDef q) =>
        q.Id == 66246
        ? q.IssuerNpc == 1000540 && q.ReceiverNpc == 1000540 && q.Previous.SequenceEqual([66245]) &&
          q.NextSeq(0) == 1 && q.NextSeq(1) == 2 && q.NextSeq(2) == 255 &&
          q.Step(1) is { Type: "talk" } rosa && rosa.TargetNpcs.SequenceEqual([1000766]) &&
          q.Step(2) is { Type: "station-proof", Kills.Count: 0 } site &&
          site.TargetEobjPlacements.SetEquals([(2001902,4268415)])
        : q.Id == 66157
        ? q.IssuerNpc == 1003929 && q.ReceiverNpc == 1003929 && q.Previous.SequenceEqual([66156]) &&
          q.NextSeq(0) == 1 && q.NextSeq(1) == 2 && q.NextSeq(2) == 255 &&
          q.Step(1) is { Type: "talk" } child && child.TargetNpcs.SequenceEqual([1003976]) &&
          q.Step(2) is { Type: "station-proof", Kills.Count: 0 } rescue && rescue.TargetNpcs.SequenceEqual([1003975])
        : q.NextSeq(0) == 1 && q.NextSeq(1) == 255 &&
        q.Step(1) is { Type: "station-proof", Kills.Count: 0 } step &&
        (q.Id switch
        {
            65843 => step.TargetEobjPlacements.SetEquals([(2000268,3505674)]),
            66039 => q.IssuerNpc == 1002061 && q.ReceiverNpc == 1002061 && q.Previous.SequenceEqual([65864]) &&
                step.TargetEobjPlacements.SetEquals([(2001368,3951891),(2001369,3951893),(2001735,4161181)]),
            66154 => q.IssuerNpc == 1003929 && q.ReceiverNpc == 1003929 && q.Previous.SequenceEqual([66046]) &&
                step.Qty == 3 && step.TodoCounter == "UI8AH" && step.TargetNpcs.Order().SequenceEqual([1003942,1003943,1003944]),
            _ => false
        });

    public QuestOutcome QuestStationReceipt(Operation op, int questId)
    {
        const string kind = "station-receipt";
        if (questId is not (65843 or 66039 or 66154 or 66157 or 66246) || stationRead?.Invoke(op,questId) is not { } receipt ||
            receipt.Owner != op.OwnerId || receipt.Character != op.CharacterId ||
            receipt.Evidence.Context.Quest != questId || receipt.Evidence.Context.Sequence != (questId is 66157 or 66246 ? 2 : 1) ||
            receipt.Evidence.Context.Zone != (questId switch { 65843 => 141, 66154 or 66157 => 145, 66246 => 152, _ => 140 }))
            return Refuse(kind,questId,"missing-station-receipt");

        return store.Mutate(op,new {kind,op.CharacterId,questId,receipt},state =>
        {
            var career = Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log = LogOf(career);
            if (!log.Active.TryGetValue(questId,out var p) || p.Seq != receipt.Evidence.Context.Sequence ||
                p.Station is not { History: not null } journal || journal.History.Length >= (questId switch { 65843 or 66157 => 4, 66154 or 66246 => 3, _ => 9 }) ||
                journal.Acceptance != receipt.Acceptance || log.Completed.Contains(questId) ||
                QRules().Catalog.Find(questId) is not { } q || !IsReceiptStation(q))
                return Refuse(kind,questId,"station-not-current");

            Proof[] history = [..journal.History, receipt.Evidence];
            var result = Project(receipt.Evidence.Context,history,true);
            if (!result.Supported || (questId == 65843 && !result.PlacedOre))
                return Refuse(kind,questId,"invalid-station-proof");

            // No item deduction or spawn inferred. Only confirmed recoveries count toward the trade.
            p.Station = journal with { History = history };
            if (questId != 66157) p.Counters["UI8AL"] = result.AL;
            if (questId == 66246) p.Counters["UI8BH"] = result.BH;
            if (questId is 66039 or 66154)
            {
                p.Counters["UI8BH"] = result.BH;
                p.Counters["UI8BL"] = result.BL;
                p.Counters["UI8AH"] = p.Counters["UI8CH"] = result.AL + result.BH + result.BL;
            }
            if (result.ThresholdReached) QuestRules.Advance(q,p);
            return new QuestOutcome(kind,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        });
    }
}
