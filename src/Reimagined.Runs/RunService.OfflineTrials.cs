namespace Reimagined.Runs;

// Only the simulator can register this route. No command or CFC notification creates a win.
public sealed partial class RunService
{
    public bool RegisterOfflineTrial(Operation op, DutySession session)
    {
        if (session.Phase != DutyPhase.Registered || session.TrialRegistration != null ||
            !MatchesTrial(session)) return false;
        int id=session.Duty.UnlockQuest;
        string attempt = session.TrialAttempt;
        var ticket = store.Mutate(op, new { kind="register-trial", op.CharacterId, session.Instance, id, attempt }, state =>
        {
            var log = LogOf(Own(state,op));
            int seq=id==66726 ? 7 : 1;
            if (QRules().Catalog.Find(id) is not {IsTrial:true} q ||
                id==66897 && (!q.OfflineLeviathan || log.Active.GetValueOrDefault(id)?.LeviathanRoute==true) ||
                id==66726 && (!q.OfflineMoogle || log.Active.GetValueOrDefault(id)?.MoogleRoute==true) ||
                !q.InstanceCfcIds.SequenceEqual([session.Duty.Cfc]) ||
                q.Step(seq)?.Type!="instance-entry" || q.NextSeq(seq)!=(id==66726?8:255) ||
                log.Completed.Contains(id) || log.Active.GetValueOrDefault(id) is not {PendingDutyReturn:null} p ||
                p.Seq!=seq) return false;
            p.TrialRegistration = attempt;
            p.TrialInstance = session.Instance;
            return true;
        });
        if (ticket) session.TrialRegistration = attempt;
        return ticket;
    }

    static bool MatchesTrial(DutySession session) => session.Instance>0 && session.HasFullParty() &&
        session.Duty is {TotalPlayers:8,Bosses.Count:0,ThunderObservation:null,LeviathanCombat:null} d &&
        (d.Cfc,d.UnlockQuest,d.Territory,d.InstanceContentRow) is (72,66897,281,20017) or (66,66726,1067,20011);

    public QuestOutcome ClearOfflineTrial(Operation op, DutySession session, DutyQuestResults results,
        int territory, int instance) =>
        store.Mutate(op,new { kind="clear-trial",op.CharacterId,session.TrialRegistration,territory,instance },state =>
        {
            var log=LogOf(Own(state,op));
            var catalog=QRules().Catalog;
            int id=session.Duty.UnlockQuest;
            if (id==66897 && (catalog.Find(id)?.OfflineLeviathan!=true || log.Active.GetValueOrDefault(id)?.LeviathanRoute==true) ||
                id==66726 && (catalog.Find(id)?.OfflineMoogle!=true || log.Active.GetValueOrDefault(id)?.MoogleRoute==true) ||
                !MatchesTrial(session) || session.Phase!=DutyPhase.Cleared || session.Instance!=instance ||
                territory!=session.Duty.Territory || catalog.Find(id) is not {IsTrial:true} || log.Completed.Contains(id) ||
                log.Active.GetValueOrDefault(id) is not {TrialRegistration:not null} p || p.Seq!=(id==66726?7:1) ||
                p.TrialRegistration!=session.TrialRegistration || p.TrialInstance!=instance)
                return Refuse("duty-cleared",id,"registered-session-required");
            var only=new ClientQuestLog();
            only.Active.Add(id,p);
            var moved=results.Apply(catalog,only,session,territory,instance);
            if (moved.Count!=1) return Refuse("duty-cleared",id,"no-result-contract");
            return new QuestOutcome("duty-cleared",id,true,null,moved[0].Entry,false,false,null,[moved[0].Entry]);
        });

    public QuestOutcome ReturnOffline66(Operation op, DutyQuestResults results, int instance, int territory) =>
        store.Mutate(op,new { kind="return-66",op.CharacterId,instance,territory },state =>
        {
            var log=LogOf(Own(state,op));
            var catalog=QRules().Catalog;
            if (catalog.Find(66726) is not {IsTrial:true,OfflineMoogle:true} || territory!=152 ||
                log.Active.GetValueOrDefault(66726)?.MoogleRoute==true ||
                results.ArrivedAfterDuty(catalog,log,66726,instance,territory) is not {} entry)
                return Refuse("return",66726,"missing-return");
            return new QuestOutcome("return",66726,true,null,entry,false,false,null,[entry]);
        });

    // The field simulator supplies the guard and independently observes arrival.
    // This binding intentionally expires on reload or a new attempt.
    public MoogleEscort.Attempt? BindEscort(Operation op,MoogleEscort escort,FieldStation station,
        int npc,int placement,int guard,string actor)
    {
        if (op.OwnerId!=station.Owner || op.CharacterId!=station.Character ||
            questRules?.Catalog.Find(66726)?.OfflineMoogle!=true) return null;
        var attempt=store.Read(state=>escort.Begin(station,LogOf(Own(state,op)),npc,placement,guard,actor,true));
        if (attempt==null) return null;
        bool bound=store.Mutate(op,new { kind="bind-escort",op.CharacterId,attempt.Id },state=>
        {
            var log=LogOf(Own(state,op));
            if (!escort.Owns(attempt,station,log) || log.Active[66726].MoogleRoute) return false;
            log.Active[66726].EscortAttempt=attempt.Id;
            return true;
        });
        if (bound) return attempt;
        escort.Revoke(attempt);
        return null;
    }

    public QuestOutcome EscortContact(Operation op,MoogleEscort escort,MoogleEscort.Attempt attempt,
        bool arrived, bool alive, int obj, int placement) =>
        store.Mutate(op,new {kind="escort-contact",op.CharacterId,attempt.Id,arrived,alive,obj,placement},state=>
        {
            var log=LogOf(Own(state,op));
            var station=attempt.Station;
            if (station.Owner!=op.OwnerId || station.Character!=op.CharacterId ||
                QRules().Catalog.Find(66726) is not {IsTrial:true,OfflineMoogle:true} q ||
                log.Active.GetValueOrDefault(66726) is not {Seq:4,MoogleRoute:false} p || p.EscortAttempt!=attempt.Id ||
                (obj,placement)!=(2003347,4550125) || !escort.Owns(attempt,station,log))
                return Refuse("escort",66726,"invalid-attempt");
            if (arrived && alive) escort.ObserveArrival(attempt,station,log);
            if (escort.Inspect(station,log,obj,placement,attempt,alive)!=MoogleEscort.Contact.ArrivalCandidate)
                return Refuse("escort",66726,"not-arrived");
            escort.Revoke(attempt);
            p.EscortAttempt=null;
            QuestRules.Advance(q,p);
            return new QuestOutcome("escort",66726,true,null,QuestRules.View(66726,p),false,false,null,[],p.Slot);
        });
}
