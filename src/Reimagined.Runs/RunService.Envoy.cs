namespace Reimagined.Runs;

// The transport host owns placement and arrival evidence. No client operation accepts this record.
public sealed partial class RunService
{
    public sealed record EnvoyFlight(int Quest, int Seq, int From, int To, int Object, int Placement);
    public sealed record EnvoyArrival(string Owner, string Character, string Acceptance, EnvoyFlight Flight, bool Arrived);
    private Func<Operation, int, EnvoyArrival?>? envoyRead;

    public void AttachEnvoyArrivals(Func<Operation, int, EnvoyArrival?> read, bool enabled = false)
    {
        if (!enabled) return;
        if (envoyRead is not null) throw new InvalidOperationException("envoy arrivals already attached");
        envoyRead = read ?? throw new ArgumentNullException(nameof(read));
    }

    // The two gangplanks are the ToDo Level objects, never the adjacent auxiliary listeners.
    public static EnvoyFlight? EnvoyLeg(int id, int seq) => (id, seq) switch
    {
        (66064,3) => new(id,seq,130,128,2001667,4103454),
        (66064,7) => new(id,seq,128,132,2001670,4103492),
        (66043,3) => new(id,seq,132,128,2001666,4103568),
        (66043,7) => new(id,seq,128,130,2001669,4103502),
        (66082,3) => new(id,seq,128,132,2001668,4103500),
        (66082,7) => new(id,seq,132,130,2001671,4103572),
        _ => null
    };

    private static bool EnvoyDefinition(QuestDef q)
    {
        if (q.Trade is not null || q.Step(5) is not { Type:"deliver-item" } delivery ||
            q.Step(255) is not { Type:"report" } report || q.NextSeq(8)!=255) return false;
        var recipients = q.Id switch
        {
            66064 => (1001029,1000460),
            66043 => (1001029,1001821),
            66082 => (1000460,1001821),
            _ => (0,0)
        };
        if (recipients.Item1==0 || !delivery.TargetNpcs.SequenceEqual([recipients.Item1]) ||
            !report.TargetNpcs.SequenceEqual([recipients.Item2])) return false;
        foreach (int seq in new[]{3,7})
            if (EnvoyLeg(q.Id,seq) is not { } leg || q.NextSeq(seq)!=seq+1 ||
                q.Step(seq) is not { Type:"envoy-flight" } st ||
                !st.TargetEobjPlacements.SetEquals([(leg.Object,leg.Placement)]) ||
                !st.TargetEobjs.SequenceEqual([leg.Object])) return false;
        return true;
    }

    public QuestOutcome QuestEnvoyArrival(Operation op,int questId)
    {
        const string kind="envoy-arrival";
        if (envoyRead?.Invoke(op,questId) is not { Arrived:true, Flight: { } leg } proof ||
            proof.Owner!=op.OwnerId || proof.Character!=op.CharacterId ||
            leg!=EnvoyLeg(questId,leg.Seq) || string.IsNullOrEmpty(proof.Acceptance))
            return Refuse(kind,questId,"missing-envoy-arrival");
        return store.Mutate(op,new {kind,op.CharacterId,questId,proof},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (!log.Active.TryGetValue(questId,out var progress) || progress.Seq!=leg.Seq ||
                progress.EnvoyAcceptance!=proof.Acceptance || log.Completed.Contains(questId) ||
                QRules().Catalog.Find(questId) is not { } q || !EnvoyDefinition(q))
                return Refuse(kind,questId,"envoy-not-current");
            if (career.TownLocation?.TerritoryId!=leg.To)
                return Refuse(kind,questId,"envoy-not-arrived");
            QuestRules.Advance(q,progress);
            return new QuestOutcome(kind,questId,true,null,QuestRules.View(questId,progress),false,false,null,[],progress.Slot);
        });
    }
}
