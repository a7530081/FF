namespace Reimagined.Runs;

// Observations must come from the authenticated server session. This contract
// does not register a dungeon in DutyCatalog or accept a client-side clear.
public sealed record ExpansionDutyEntrance(int Zone,int Level,int Object,int Handler,int Option,int Guide);
public sealed record ExpansionDutyReturn(int DepartedInstance,int Zone,int Level,int Slot,bool? SequenceZeroExcluded);

public sealed partial class RunService
{
    public bool BindExpansionDuty(Operation op,ExpansionDutyCatalog duties,DutySession session,ExpansionDutyEntrance entrance)
    {
        var d=session.Duty;
        if (duties.Find(d.Cfc) is not { MainOwned:false, Source:"registered-inert", ItemLevelRequired:{} level } entry ||
            ExpansionDutySteps.ForQuest(entry.Key.Quest) is not {} route || !route.Matches(entry.Key) ||
            !route.MatchesEntry(entrance.Zone,entrance.Level,entrance.Object,entrance.Handler,entrance.Option,entrance.Guide) ||
            d.LevelRequired!=entry.Key.Level || d.LevelSync!=entry.Key.Sync || d.TimeLimitMin!=entry.Key.Minutes ||
            !session.CanEnrol(route)) return false;
        var profile=ReadExpansionDutyProfile(op.OwnerId,op.CharacterId,entry.Key);
        if (!profile.StepBound || profile.Busy || profile.Completed || profile.QuestSequence!=route.Seq ||
            profile.Level<entry.Key.Level || level>0 && (profile.ItemLevel==null || profile.ItemLevel<level)) return false;
        string token=Guid.NewGuid().ToString("N");
        bool ok=store.Mutate(op,new {kind="expansion-registration",op.CharacterId,session.Instance,route.Quest,entrance,token},state=>
        {
            var career=Own(state,op);
            if (QRules().Catalog.Find(route.Quest) is not {} def || !route.IsBound(def) ||
                BusyForExpansion(state,career) ||
                BatchProgressBlock(career,def,route.Seq)!=null ||
                level>0 && (career.ClientInventory==null || ItemRules().ItemLevel(career.ClientInventory)<level) ||
                career.ClientQuests?.Active.GetValueOrDefault(route.Quest) is not {PendingDutyReturn:null} p ||
                p.GatewayTransfer is {Arrived:false} || p.ExpansionRegistration is {Returned:true})
                return false;
            p.ExpansionRegistration=new(token,session.Instance);
            return true;
        });
        if (ok) session.Enrol(route,op,token);
        return ok;
    }

    // Stage one records a pending return, with no rewards and no write to the
    // historical clear set. A replay or ordinary duty notification cannot consume it.
    public QuestOutcome ConfirmExpansionDuty(Operation op,DutySession session,int instance,int territory) =>
        store.Mutate(op,new {kind="expansion-clear",op.CharacterId,instance,territory,session.Duty.Cfc},state=>
        {
            var career=Own(state,op);
            var id=session.Duty.UnlockQuest;
            if (!ExpansionDutySteps.Enabled || ExpansionDutySteps.ForQuest(id) is not {} route ||
                session.Phase!=DutyPhase.Cleared || session.Instance!=instance || route.Zone!=territory ||
                session.ExpansionObjectives!=6 || QRules().Catalog.Find(id) is not {} def || !route.IsBound(def) ||
                BatchProgressBlock(career,def,route.Seq)!=null ||
                career.ClientQuests?.Active.GetValueOrDefault(id) is not {PendingDutyReturn:null} p ||
                !session.Enrolled(op,route,p.ExpansionRegistration))
                return Refuse("duty-clear",id,"expansion-result-required");
            QuestRules.Advance(def,p);
            p.PendingDutyReturn=new(id,route.Cfc,instance,territory,p.Seq,route.ReturnZone);
            return new QuestOutcome("duty-clear",id,true,null,QuestRules.View(id,p),false,false,null,[],p.Slot);
        });

    // Only a separately confirmed arrival may lead to the report stage. A
    // missing earlier script predicate is unknown, never an implied success.
    public QuestOutcome ArriveExpansionDuty(Operation op,DutySession session,ExpansionDutyReturn arrival) =>
        store.Mutate(op,new {kind="expansion-arrival",op.CharacterId,session.Instance,session.Duty.Cfc,arrival},state=>
        {
            var career=Own(state,op);
            var id=session.Duty.UnlockQuest;
            if (!ExpansionDutySteps.Enabled || ExpansionDutySteps.ForQuest(id) is not {} route ||
                session.Phase!=DutyPhase.Left || session.Instance!=arrival.DepartedInstance ||
                arrival.Zone!=route.ReturnZone || arrival.Level!=route.ReturnLevel || arrival.Slot!=route.ReturnSlot ||
                (route.NeedsSeqZero==1 && arrival.SequenceZeroExcluded!=true) ||
                QRules().Catalog.Find(id) is not {} def || !route.IsBound(def) ||
                BatchProgressBlock(career,def,route.Seq+1)!=null ||
                career.ClientQuests?.Active.GetValueOrDefault(id) is not {ExpansionRegistration:{} visit} p ||
                !session.Enrolled(op,route,visit) ||
                p.PendingDutyReturn!=new DutyReturnReceipt(id,route.Cfc,session.Instance,route.Zone,route.Seq+1,arrival.Zone))
                return Refuse("zone-arrival",id,"expansion-return-required");
            QuestRules.Advance(def,p);
            p.ExpansionRegistration=visit with {Returned=true};
            return new QuestOutcome("zone-arrival",id,true,null,QuestRules.View(id,p),false,false,null,[],p.Slot);
        });
}
