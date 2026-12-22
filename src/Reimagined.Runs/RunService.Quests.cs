namespace Reimagined.Runs;

/// <summary>What a shop transaction did (JSON-safe; the save store round-trips results).</summary>
public sealed record ShopOutcome(string Op, bool Accepted, string? Reason, int ShopId, int Item, int Qty, long Total, List<SlotChange> Changed, long GilAfter, List<string> Notes);

/// <summary>E20 owner item 4: one buy-back line (recently sold stack, unit price = the sell price paid).</summary>
public sealed record BuybackLine(int ShopId, int Item, int Qty, long UnitPrice, bool Hq, int Condition)
{
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ItemLook? Look { get; init; }
}

public sealed record AttuneOutcome(bool Accepted, string? Reason, bool NewlyAttuned, int Id);

/// <summary>
/// Quest log, aetheryte attunement and shops of the original-client route (work/lane-events/PATCH.md). New file. Persistence is
/// Career.ClientQuests (State.cs hunk). Rewards use the TC inventory of RunService.Items.cs. Everything is an engineering model, not client behaviour.
/// </summary>
public sealed partial class RunService
{
    private QuestRules? questRules;
    private ShopCatalog? shopCatalog;

    public void AttachQuests(QuestCatalog quests, ShopCatalog? shops = null) { questRules = new QuestRules(quests); shopCatalog = shops; }

    // A stripped-down host must not accept route operations or synthetic prerequisites
    // just because the site validator was left out of its wiring.
    public bool IsCompiledRoute(int id) => questRules?.Catalog.Find(id)?.CompiledRoute == true;

    public bool ProtectsCompiledGrant(int id) => questRules?.Catalog.Quests.Values.Any(
        q => q.CompiledRoute && (q.Id == id || q.Previous.Contains(id))) == true;

    // A confirmed prompt can authorize one observation stream on this service.
    private readonly string marshalSession=Guid.NewGuid().ToString("N");
    public QuestOutcome MarshalCheck(Operation op,int npc,int placement,int scene,int battle,int answer) =>
        store.Mutate(op,new {kind="marshal-check",op.CharacterId,npc,placement,scene,battle,answer},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if ((npc,placement,scene,battle,answer)!=(1010046,5041818,6,101,1) ||
                !QuestRules.MarshalEnabled || QRules().Catalog.Find(65624) is not {} q || !Marshal101.Ready(q) ||
                log.Completed.Contains(65624) || log.Active.GetValueOrDefault(65624) is not
                    {Seq:3,Marshal101Won:false,CurrentMarshal:null} p || p.MarshalPrompt && p.MarshalSession==marshalSession)
                return Refuse("battle-check",65624,"invalid-marshal-prompt");
            p.MarshalPrompt=true;
            p.MarshalSession=marshalSession;
            return new QuestOutcome("battle-check",65624,true,null,QuestRules.View(65624,p),false,false,null,[],p.Slot);
        });

    // Offline only. Simulate with isolated progress: even a valid win followed
    // by extraneous observations must leave the live journal at sequence 3.
    public QuestOutcome ReplayMarshal101(Operation op,QuestBattleDef def,int zone,int npc,int placement,
        int scene,bool accepted,IReadOnlyList<DuelObservation> observations) =>
        store.Mutate(op,new {kind="replay-marshal101",op.CharacterId,def,zone,npc,placement,scene,accepted,observations},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (log.Active.GetValueOrDefault(65624) is not {Seq:3,MarshalPrompt:true,Marshal101Won:false} p ||
                p.MarshalSession!=marshalSession || log.Completed.Contains(65624))
                return Refuse("replay-marshal101",65624,"prompt-required");
            p.MarshalPrompt=false;
            p.MarshalSession=null;
            var attempt=new QuestProgress {Seq=3,Slot=p.Slot,AcceptJob=p.AcceptJob,MarshalPrompt=true};
            var isolated=new ClientQuestLog();
            isolated.Active.Add(65624,attempt);
            if (!QuestRules.MarshalEnabled || QRules().Catalog.Find(65624) is not {} q ||
                Marshal101.Begin(isolated,q,def,0,zone,npc,placement,scene,accepted) is not {} run)
                return Refuse("replay-marshal101",65624,"wrong-prompt");
            run.Start();
            var seen=new HashSet<string>(StringComparer.Ordinal);
            for (int i=0;i<observations.Count;i++)
            {
                var e=observations[i];
                if (e.Defeated!=null && (e.Down || !seen.Add(e.Defeated)))
                    return Refuse("replay-marshal101",65624,"invalid-defeat");
                var step=run.Observe(isolated,q,e.Zone,e.Seconds,e.Down,e.Defeated);
                if (step==null || step.Phase=="lost" || step.Reason!=null)
                    return Refuse("replay-marshal101",65624,step?.Reason??"invalid-observation");
                if (step.Phase!="won") continue;
                if (i!=observations.Count-1 || !attempt.Marshal101Won || attempt.Seq!=255)
                    return Refuse("replay-marshal101",65624,"invalid-finish");
                QuestRules.Advance(q,p);
                p.Marshal101Won=true;
                return new QuestOutcome("replay-marshal101",65624,true,null,QuestRules.View(65624,p),false,false,null,[],p.Slot);
            }
            return Refuse("replay-marshal101",65624,"unfinished");
        });

    // Registration evidence comes from the same rules that perform each interaction.
    public bool HasDawnStep(int id,int prerequisite) =>
        QuestRules.IsDawnQuest(id) && questRules?.Catalog.Find(id) is { Previous:[var before] } quest &&
        before==prerequisite && questRules.DawnReady(quest);

    public bool ArchonReady => QuestBattlePrompt.ArchonTrial && questRules?.Catalog.Find(70057) is {} q &&
        QuestRules.ArchonShape(q) && questRules.Catalog.Battles.Served(q.Id);

    // A field visit is legitimate at the outbound marker. The instance host
    // separately validates the generation, combat result and return to the field.
    public bool ArchonEntryReady(Operation op) => ArchonReady && store.Read(state =>
    {
        var c=Own(state,op);
        return c.SelectedJobId!="BLU" && Level(c,c.SelectedJobId)>=49 && c.ClientQuests is {} log &&
            log.Completed.Contains(66058) && log.Completed.Overlaps([66236,66237,66238]) &&
            !log.Completed.Contains(70057) && !log.Active.ContainsKey(66572) &&
            BattleStageReceipt.CanEngage5060(log.Active.GetValueOrDefault(70057));
    });

    // Offline 5063. The scene can request an attempt, but only the trusted
    // battlefield simulator calls BridgeStep. No client operation supplies a win.
    public string? BridgeRun(Operation op) => store.Read(state =>
        Own(state,op).ClientQuests?.Active.GetValueOrDefault(70127) is
            {Seq:1,BridgeAttempt:{Won:false,Failed:false} attempt} ? attempt.RunId : null);

    public QuestOutcome BridgeStart(Operation op,int npc,bool confirmed) =>
        store.Mutate(op,new {kind="bridge-start",op.CharacterId,npc,confirmed},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (npc!=1006454 || !confirmed || QRules().Catalog.Find(70127) is not {} q || !QuestRules.BridgeReady(q) ||
                log.Completed.Contains(70127) || log.Active.GetValueOrDefault(70127) is not
                    {Seq:1,BridgeAttempt:null,BridgeReturned:false,PendingDutyReturn:null} p)
                return Refuse("talk",70127,"invalid-bridge-prompt");
            p.BridgeAttempt=BridgeDefense.Start(Guid.NewGuid().ToString("N"));
            return new QuestOutcome("talk",70127,true,null,QuestRules.View(70127,p),false,false,null,[],p.Slot);
        });

    public QuestOutcome BridgeStep(Operation op,int territory,int instanceContent,BridgeEvent e) =>
        store.Mutate(op,new {kind="bridge-step",op.CharacterId,territory,instanceContent,e},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (territory!=BridgeDefense.Territory || instanceContent!=BridgeDefense.InstanceContent ||
                QRules().Catalog.Find(70127) is not {} q || !QuestRules.BridgeReady(q) || log.Completed.Contains(70127) ||
                log.Active.GetValueOrDefault(70127) is not
                    {Seq:1,BridgeAttempt:{} attempt,BridgeReturned:false,PendingDutyReturn:null} p ||
                attempt.Step(e) is not {} next) return Refuse("bridge-step",70127,"invalid-bridge-event");
            p.BridgeAttempt=next.Failed ? null : next;
            if (next.Won) QuestRules.Advance(q,p);
            return new QuestOutcome("bridge-step",70127,true,null,QuestRules.View(70127,p),false,false,null,[],p.Slot);
        });

    public QuestOutcome BridgeReturn(Operation op,int territory,int source,bool flag1) =>
        store.Mutate(op,new {kind="bridge-return",op.CharacterId,territory,source,flag1},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (territory!=155 || source!=BridgeDefense.Territory || flag1 ||
                QRules().Catalog.Find(70127) is not {} q || !QuestRules.BridgeReady(q) || log.Completed.Contains(70127) ||
                log.Active.GetValueOrDefault(70127) is not {Seq:2,BridgeReturned:false,PendingDutyReturn:null} p ||
                !QuestRules.BridgeWon(p)) return Refuse("scene-finished",70127,"invalid-bridge-return");
            p.BridgeReturned=true;
            QuestRules.Advance(q,p);
            return new QuestOutcome("scene-finished",70127,true,null,QuestRules.View(70127,p),false,false,null,[],p.Slot);
        });

    // Offline only. Never accept a client-originated clear. Keep Snow operation
    // keys and serialized progress fields stable across reloads.
    private DutyQuestResults? thunderResults;
    public void AttachThunderResults(DutyQuestResults results) => thunderResults=results;
    private static readonly OfflineRoute ThunderDuty=new(69421,"thunder",77,374,8,5,QuestRules.ThunderReady);
    public bool RegisterThunder(Operation op,DutySession session) => RegisterOffline(op,session,ThunderDuty,thunderResults);
    public QuestOutcome ThunderClear(Operation op,DutySession session,int zone,int instance) =>
        ClearOffline(op,session,zone,instance,ThunderDuty,thunderResults);
    public QuestOutcome ThunderReturn(Operation op,int zone) => ReturnOffline(op,zone,ThunderDuty,thunderResults);

    private DutyQuestResults? snowResults, iceResults, towerResults, riftResults;
    public void AttachRiftResults(DutyQuestResults results) => riftResults=results;

    // First arrival at 351 is independent of the later return from 426.
    public QuestOutcome RiftArrival(Operation op,int observedTerritory) =>
        store.Mutate(op,new {kind="rift-arrival",op.CharacterId,observedTerritory},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (observedTerritory!=351 || !RiftDuty.Configured(riftResults) ||
                QRules().Catalog.Find(65905) is not {} q || !QuestRules.RiftReady(q) ||
                log.Completed.Contains(65905) || log.Active.GetValueOrDefault(65905) is not
                    {Seq:2,RiftArrived:false,RiftRegistration:null,RiftInstance:0,RiftReturned:false,PendingDutyReturn:null} p)
                return Refuse("scene-finished",65905,"invalid-rift-arrival");
            p.RiftArrived=true;
            QuestRules.Advance(q,p);
            return new QuestOutcome("scene-finished",65905,true,null,QuestRules.View(65905,p),false,false,null,[],p.Slot);
        });

    public void AttachTowerResults(DutyQuestResults results) => towerResults=results;
    public void AttachSnowResults(DutyQuestResults results) => snowResults=results;
    public void AttachIceResults(DutyQuestResults results) => iceResults=results;

    public QuestOutcome IceTalk(Operation op,int npc,int previousScene,int scene) =>
        store.Mutate(op,new {kind="ice-talk",op.CharacterId,npc,previousScene,scene},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if ((npc,previousScene,scene)!=(1009996,2,3) || iceResults==null ||
                QRules().Catalog.Find(65620) is not {} q || !QuestRules.IceReady(q) ||
                log.Completed.Contains(65620) || log.Active.GetValueOrDefault(65620) is not {Seq:1} p)
                return Refuse("talk",65620,"invalid-ice-introduction");
            QuestRules.Advance(q,p);
            return new QuestOutcome("talk",65620,true,null,QuestRules.View(65620,p),false,false,null,[],p.Slot);
        });

    private sealed record OfflineRoute(int Quest,string Key,int Cfc,int Zone,int Size,int ClearSeq,Func<QuestDef,bool> Ready)
    {
        public bool Configured(DutyQuestResults? results) =>
            results?.HasOfflineRoute(Quest,Cfc,Zone,ClearSeq,Size)==true;
        public bool Matches(DutySession session) =>
            session.Instance>0 && session.Duty.Cfc==Cfc && session.Duty.Territory==Zone &&
            (Quest!=69421 || session.Launch.Territory==152) &&
            (Quest!=65905 || session.Launch.Territory==351) &&
            session.Duty.TotalPlayers==Size && session.Duty.UnlockQuest==Quest && session.Duty.Bosses.Count==0 && session.HasFullParty();
        public string? Registration(DutySession s) => Quest switch {66726=>s.MoogleRegistration,69421=>s.ThunderRegistration,65611=>s.SnowRegistration,65620=>s.IceRegistration,65902=>s.TowerRegistration,65905=>s.RiftRegistration,_=>throw new InvalidOperationException()};
        public string? Registration(QuestProgress p) => Quest switch {66726=>p.MoogleRegistration,69421=>p.ThunderRegistration,65611=>p.SnowRegistration,65620=>p.IceRegistration,65902=>p.TowerRegistration,65905=>p.RiftRegistration,_=>throw new InvalidOperationException()};
        public int Instance(QuestProgress p) => Quest switch {66726=>p.MoogleInstance,69421=>p.ThunderInstance,65611=>p.SnowInstance,65620=>p.IceInstance,65902=>p.TowerInstance,65905=>p.RiftInstance,_=>throw new InvalidOperationException()};
        public bool Returned(QuestProgress p) => Quest switch {66726=>p.MoogleReturned,69421=>p.ThunderReturned,65611=>p.SnowReturned,65620=>p.IceReturned,65902=>p.TowerReturned,65905=>p.RiftReturned,_=>throw new InvalidOperationException()};
    }
    private static readonly OfflineRoute SnowDuty=new(65611,"snow",27,1062,4,4,QuestRules.SnowReady);
    private static readonly OfflineRoute IceDuty=new(65620,"ice",79,377,8,4,QuestRules.IceReady);
    private static readonly OfflineRoute RiftDuty=new(65905,"rift",84,426,8,3,QuestRules.RiftReady);
    private static readonly OfflineRoute TowerDuty=new(65902,"tower",32,1063,4,3,QuestRules.TowerReady);

    public bool RegisterRift(Operation op,DutySession session) => RegisterOffline(op,session,RiftDuty,riftResults);
    public bool RegisterTower(Operation op,DutySession session) => RegisterOffline(op,session,TowerDuty,towerResults);

    public bool RegisterSnow(Operation op,DutySession session) => RegisterOffline(op,session,SnowDuty,snowResults);
    public bool RegisterIce(Operation op,DutySession session) =>
        RegisterOffline(op,session,IceDuty,iceResults);

    private bool RegisterOffline(Operation op,DutySession session,OfflineRoute route,DutyQuestResults? results)
    {
        if (!route.Configured(results) || session.Phase!=DutyPhase.Registered || !route.Matches(session) ||
            route.Registration(session) is {} prior && prior!=op.Id) return false;
        bool bound=store.Mutate(op,new {kind=route.Key+"-registration",op.CharacterId,session.Instance},state =>
        {
            var log=LogOf(Own(state,op));
            if (QRules().Catalog.Find(route.Quest) is not {} q || !route.Ready(q) ||
                log.Completed.Contains(route.Quest) || log.Active.GetValueOrDefault(route.Quest) is not
                    {PendingDutyReturn:null} p || p.Seq!=route.ClearSeq || route.Returned(p)) return false;
            if (route==RiftDuty && !p.RiftArrived) return false;
            if (route==ThunderDuty && !p.ThunderArrived) return false;
            if (route==ThunderDuty) (p.ThunderInstance,p.ThunderRegistration)=(session.Instance,op.Id);
            else if (route==SnowDuty) (p.SnowInstance,p.SnowRegistration)=(session.Instance,op.Id);
            else if (route==RiftDuty) (p.RiftInstance,p.RiftRegistration)=(session.Instance,op.Id);
            else if (route==TowerDuty) (p.TowerInstance,p.TowerRegistration)=(session.Instance,op.Id);
            else (p.IceInstance,p.IceRegistration)=(session.Instance,op.Id);
            return true;
        });
        if (bound)
        {
            if (route==ThunderDuty) session.ThunderRegistration=op.Id;
            else if (route==SnowDuty) session.SnowRegistration=op.Id;
            else if (route==RiftDuty) session.RiftRegistration=op.Id;
            else if (route==TowerDuty) session.TowerRegistration=op.Id;
            else session.IceRegistration=op.Id;
        }
        return bound;
    }

    public QuestOutcome RiftClear(Operation op,DutySession session,int observedTerritory,int observedInstance) =>
        ClearOffline(op,session,observedTerritory,observedInstance,RiftDuty,riftResults);
    public QuestOutcome TowerClear(Operation op,DutySession session,int observedTerritory,int observedInstance) =>
        ClearOffline(op,session,observedTerritory,observedInstance,TowerDuty,towerResults);
    public QuestOutcome SnowClear(Operation op,DutySession session,int observedTerritory,int observedInstance) =>
        ClearOffline(op,session,observedTerritory,observedInstance,SnowDuty,snowResults);
    public QuestOutcome IceClear(Operation op,DutySession session,int observedTerritory,int observedInstance) =>
        ClearOffline(op,session,observedTerritory,observedInstance,IceDuty,iceResults);

    private QuestOutcome ClearOffline(Operation op,DutySession session,int observedTerritory,int observedInstance,
        OfflineRoute route,DutyQuestResults? results)
    {
        object receipt=route==MoogleDuty
            ? new {kind="moogle-clear",op.CharacterId,session.Instance,session.MoogleRegistration,observedTerritory,observedInstance}
            : route==ThunderDuty
            ? new {kind="thunder-clear",op.CharacterId,session.Instance,session.ThunderRegistration,observedTerritory,observedInstance}
            : route==SnowDuty
            ? new {kind="snow-clear",op.CharacterId,session.Instance,session.SnowRegistration,observedTerritory,observedInstance}
            : route==RiftDuty
            ? new {kind="rift-clear",op.CharacterId,session.Instance,session.RiftRegistration,observedTerritory,observedInstance}
            : route==TowerDuty
            ? new {kind="tower-clear",op.CharacterId,session.Instance,session.TowerRegistration,observedTerritory,observedInstance}
            : new {kind="ice-clear",op.CharacterId,session.Instance,session.IceRegistration,observedTerritory,observedInstance};
        return store.Mutate(op,receipt,state =>
        {
            var log=LogOf(Own(state,op));
            var catalog=QRules().Catalog;
            if (results==null || catalog.Find(route.Quest) is not {} q || !route.Ready(q) ||
                session.Phase!=DutyPhase.Cleared || !route.Matches(session) ||
                route==MoogleDuty && (!MoogleRouteReady || !session.MoogleFieldCleared || !session.MooglePartyCurrent) ||
                log.Completed.Contains(route.Quest) || log.Active.GetValueOrDefault(route.Quest) is not
                    {PendingDutyReturn:null} p || p.Seq!=route.ClearSeq || route.Returned(p) || route.Registration(p)==null ||
                route.Registration(p)!=route.Registration(session) || route.Instance(p)!=observedInstance)
                return Refuse("duty-cleared",route.Quest,route.Key+"-clear-required");
            var only=new ClientQuestLog();
            only.Active.Add(route.Quest,p);
            var moved=results.Apply(catalog,only,session,observedTerritory,observedInstance);
            if (moved.Count!=1) return Refuse("duty-cleared",route.Quest,route.Key+"-result-required");
            return new QuestOutcome("duty-cleared",route.Quest,true,null,moved[0].Entry,false,false,null,[moved[0].Entry]);
        });
    }

    public QuestOutcome RiftScene(Operation op,int observedTerritory) => ReturnOffline(op,observedTerritory,RiftDuty,riftResults);
    public QuestOutcome TowerScene(Operation op,int observedTerritory) => ReturnOffline(op,observedTerritory,TowerDuty,towerResults);
    public QuestOutcome SnowScene(Operation op,int observedTerritory) => ReturnOffline(op,observedTerritory,SnowDuty,snowResults);
    public QuestOutcome IceScene(Operation op,int observedTerritory) => ReturnOffline(op,observedTerritory,IceDuty,iceResults);

    private QuestOutcome ReturnOffline(Operation op,int observedTerritory,OfflineRoute route,DutyQuestResults? results) =>
        store.Mutate(op,new {kind=route.Key+"-scene",op.CharacterId,observedTerritory},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            var catalog=QRules().Catalog;
            if (results==null || catalog.Find(route.Quest) is not {} q || !route.Ready(q) ||
                log.Completed.Contains(route.Quest) || log.Active.GetValueOrDefault(route.Quest) is not {} p || p.Seq!=route.ClearSeq+1 ||
                route.Registration(p)==null || route.Returned(p) ||
                route==MoogleDuty && (!MoogleRouteReady || !p.MoogleRoute || observedTerritory!=152) ||
                results.ArrivedAfterDuty(catalog,log,route.Quest,route.Instance(p),observedTerritory) is not {} entry)
                return Refuse("scene-finished",route.Quest,route.Key+"-return-required");
            if (route==MoogleDuty) p.MoogleReturned=true;
            else if (route==ThunderDuty) p.ThunderReturned=true;
            else if (route==SnowDuty) p.SnowReturned=true;
            else if (route==RiftDuty) p.RiftReturned=true;
            else if (route==TowerDuty) p.TowerReturned=true;
            else p.IceReturned=true;
            return new QuestOutcome("scene-finished",route.Quest,true,null,entry,false,false,null,[]);
        });

    // Codex K1 wiring: reads only active, uncredited members; does not invent missing placement coordinates.
    public List<StoryQuestSpawn> QuestFieldSpawns(Operation operation) => store.Mutate(operation,
        new { kind = "quest-field-spawns", operation.CharacterId }, state =>
    {
        var rules = QRules(); var career = Own(state, operation); var log = LogOf(career); var result = new List<StoryQuestSpawn>();
        AddStationField(operation,log,result);
        ExpansionField.AddPending(rules.Catalog,log,result);
        AddBatchHunts(career,result);
        if (log.Active.GetValueOrDefault(66728) is {Seq:>=3 and <=6} trail &&
            rules.Catalog.Find(66728) is {} trailQuest && WhiteTrailReady(trailQuest))
            AddTrailEnemies(WhiteRoute,trail,result);
        if (log.Active.GetValueOrDefault(66882) is {Seq:2} theft &&
            rules.Catalog.Find(66882) is {} theftQuest && CrystalTheftReady(theftQuest))
            AddTrailEnemies(TheftRoute,theft,result);
        if (log.Active.GetValueOrDefault(65610) is {Seq:1} strike &&
            rules.Catalog.Find(65610) is {} strikeQuest && StrikeReady(strikeQuest))
            AddTrailEnemies(StrikeRoute,strike,result);
        if (log.Active.GetValueOrDefault(65589) is {Seq:3 or 4} fourth &&
            rules.Catalog.Find(65589) is {} fourthQuest && FourthReady(fourthQuest) && RestoreFourth(fourth) is {} currentFourth)
            result.AddRange(currentFourth.Remaining);
        foreach (var route in ForkRoutes)
            if (log.Active.GetValueOrDefault(route.Quest) is {} fork &&
                rules.Catalog.Find(route.Quest) is {} forkDef && QuestRules.ForkReady(forkDef))
                AddTrailEnemies(route,fork,result);
        if (log.Active.GetValueOrDefault(65954) is {Seq:4 or 5} crossroads &&
            rules.Catalog.Find(65954) is {} crossroadsQuest && CrossroadsReady(crossroadsQuest))
            AddTrailEnemies(CrossroadsRoute,crossroads,result);
        if (log.Active.GetValueOrDefault(65904) is {Seq:3 or 4} intercept &&
            rules.Catalog.Find(65904) is {} interceptQuest && InterceptReady(interceptQuest))
            AddTrailEnemies(InterceptRoute,intercept,result);
        if (log.Active.GetValueOrDefault(65900) is {Seq:2} market &&
            rules.Catalog.Find(65900) is {} marketQuest && MarketReady(marketQuest))
            AddTrailEnemies(MarketRoute,market,result);
        if (log.Active.GetValueOrDefault(65613) is {Seq:5} harriers &&
            rules.Catalog.Find(65613) is {} harriersQuest && HarriersReady(harriersQuest))
            AddTrailEnemies(HarriersRoute,harriers,result);
        if (log.Active.GetValueOrDefault(66995) is {Seq:3} frost &&
            rules.Catalog.Find(66995) is {} frostQuest && FrostReady(frostQuest))
            AddTrailEnemies(FrostRoute,frost,result);
        if (log.Active.GetValueOrDefault(69419) is {Seq:1} uprising &&
            rules.Catalog.Find(69419) is {} uprisingQuest && UprisingReady(uprisingQuest))
            AddTrailEnemies(UprisingRoute,uprising,result);
        if (log.Active.GetValueOrDefault(66888) is {Seq:2} caravan &&
            rules.Catalog.Find(66888) is {} caravanQuest && CaravanReady(caravanQuest))
            AddTrailEnemies(CaravanRoute,caravan,result);
        if (log.Active.GetValueOrDefault(66894) is {Seq:2} scouts &&
            rules.Catalog.Find(66894) is {} scoutsQuest && ScoutsReady(scoutsQuest))
            AddTrailEnemies(ScoutRoute,scouts,result);
        if (log.Active.GetValueOrDefault(66895) is {Seq:>=1 and <=3} gates &&
            rules.Catalog.Find(66895) is {} gatesQuest && GatesReady(gatesQuest) && RestoreGates(gates) is {} currentGate)
            result.AddRange(currentGate.Remaining);
        if (log.Active.GetValueOrDefault(69410) is {Seq:5,Station.History:[var enteredChase]} && enteredChase==ChaseRange &&
            rules.Catalog.Find(69410) is {} chaseQuest && ChaseReady(chaseQuest))
            result.Add(new(69410,5,4500980,687,"\u7070\u767d\u53e4\u535c",320,50,137,
                24.234,53.235,487.526,2.0233,null,"TC Level 4500980; legacyQuest candidate 687 GaiUse103, XxaUse103 nameplate OPEN"));
        if (log.Active.GetValueOrDefault(66335) is {Seq:1,Station.History:[var enteredJoin]} && enteredJoin==JoinRange &&
            rules.Catalog.Find(66335) is {} joinQuest && JoinReady(joinQuest))
            result.Add(new(66335,1,4299601,207,"\u6d6e\u6e38\u4e4b\u773c",182,29,154,
                -302.16,-49.999,330.56,-.5891,null,"TC Level 4299601; legacyQuest name and level, trigger shape inferred"));
        if (log.Active.GetValueOrDefault(66322) is {Seq:1,Station.History:[var searchSite]} && searchSite==FloatingSearch &&
            rules.Catalog.Find(66322) is {} searchTrial && FloatingReady(searchTrial))
            result.Add(new(66322,1,4285321,1985,"\u52a0\u91cd\u798d\u8718\u880d",1899,29,154,
                -264.121,-54.659,316.463,2.8398,null,"TC Level 4285321; legacyQuest candidate name and level, search timing inferred"));
        if (log.Active.GetValueOrDefault(66311) is {Seq:3} rescue && rules.Catalog.Find(66311) is {} goblin &&
            AmbushReady(goblin) && AmbushRemaining(66311,rescue.Station)==1)
            result.Add(new(66311,3,4278416,2001,"\u54e5\u5e03\u6797\u4f0f\u5175",1909,27,153,
                353.458,-3.223,56.478,-2.7843,null,"TC Level 4278416; legacyQuest name and level, timing inferred"));
        if (log.Active.GetValueOrDefault(66314) is {Seq:1} youth && rules.Catalog.Find(66314) is {} wilred && AmbushReady(wilred))
        {
            int remaining=AmbushRemaining(66314,youth.Station);
            const string label="\u963f\u62c9\u7c73\u683c\u7684\u5e74\u8f15\u4eba";
            if((remaining&1)!=0) result.Add(new(66314,1,4279871,1984,label,2257,27,146,
                -187.714,18.789,-553.975,-2.2077,null,"TC Level 4279871; legacyQuest name and level, timing inferred"));
            if((remaining&2)!=0) result.Add(new(66314,1,4279874,1984,label,2258,27,146,
                -195.718,18.918,-550.314,2.5704,null,"TC Level 4279874; legacyQuest name and level, timing inferred"));
        }
        if (rules.Catalog.Find(69398) is {} pursuit && PursuitReady(pursuit) &&
            log.Active.GetValueOrDefault(69398) is {Seq:2,Station.History:[{Kind:StationObjectives.ActionKind.Talk,
                Target:1006201,Instance:4250811}]})
            result.Add(new(69398,2,4293402,59,"\u7b2c\u4e09\u5927\u968a\u9a0e\u58eb",62,23,153,
                -69.358,3.838,-34.245,.331,null,"TC Level 4293402; legacyQuest name and level, timing inferred"));
        if (rules.Catalog.Find(66274) is {} survey && SurveyReady(survey) &&
            log.Active.GetValueOrDefault(66274) is {Seq:1,Station:{} investigation})
        {
            for(int i=0;i<SurveyGroup.Length;i++)
            {
                var m=SurveyGroup[i];
                if (investigation.History.Any(h=>h.Instance==(i==0 ? 4268899 : 4268900)) &&
                    !investigation.History.Any(h=>h.Instance==m.Row))
                    result.Add(new(66274,1,m.Row,m.Name,m.Label,m.Base,m.Level,153,m.X,m.Y,m.Z,m.Yaw,null,
                        "TC Level 153 and legacyQuest row; search grouping inferred"));
            }
        }
        if (rules.Catalog.Find(66255) is {} supply && SupplyReady(supply) &&
            log.Active.GetValueOrDefault(66255) is {Seq:3,Station:{History.Length:>0} forest} &&
            forest.History[0].Instance==4289786)
        {
            for (int i=0;i<SupplyGroup.Length;i++)
            {
                var m=SupplyGroup[i];
                if (!forest.History.Any(h=>h.Instance==m.Row))
                    result.Add(new(66255,3,m.Row,58+i,m.Name,1895+i,m.Level,152,m.X,m.Y,m.Z,m.Yaw,null,
                        "TC Level 152 and matching legacyQuest row; range timing inferred"));
            }
        }
        if (rules.Catalog.Find(66292) is {} beacon && BeaconReady(beacon) &&
            log.Active.GetValueOrDefault(66292) is {Seq:1,Station.History:[var ignition]} && ignition==IgniteBeacon)
            result.Add(new(66292,1,4279981,1997,"\u9ab8\u65c5\u5718\u5175\u5352",363,25,145,
                321.976,17.233,-249.201,-2.0656,null,"TC Level 4279981 and legacyQuest 145; ignition timing inferred"));
        if (rules.Catalog.Find(66246) is {} milkroot && MilkrootReady(milkroot) &&
            log.Active.GetValueOrDefault(66246) is {Seq:2,Station.History:[{Kind:StationObjectives.ActionKind.ApplyLiquid,
                Target:2001902,Instance:4268415,Item:2000571}]})
            result.Add(new(66246,2,4277224,33,"\u98df\u8150\u7378",33,20,152,-391.547,-.018,191.454,1.59339,null,
                "TC Level 4277224 and legacyQuest 152; appearance on use inferred"));
        if (CampReady && rules.Catalog.Find(66157) is {IsTrial:true} camp && IsReceiptStation(camp) &&
            log.Active.GetValueOrDefault(66157) is {Seq:2,Station:{History.Length:>0} journal} &&
            journal.History[0].Instance==4102016)
        {
            foreach (var (row,x,y,z,yaw) in new[]{(4102012,-420.5041,-.4149,-280.6394,1.38677),
                                                  (4102013,-419.3069,-.206,-278.424,2.61038)})
                if (!journal.History.Any(h=>h.Instance==row))
                    result.Add(new(66157,2,row,1218+row-4102012,row==4102012?"\u8150\u5c4d\u5b88\u885b":"\u8150\u5c4d\u6cd5\u5e2b",
                        18+row-4102012,13,145,x,y,z,yaw,null,"TC Level 145; legacy matching names and levels"));
        }
        if (rules.Catalog.Find(66154) is {IsTrial:true} recovery && IsReceiptStation(recovery) &&
            log.Active.GetValueOrDefault(66154) is {Seq:1,Station:not null} active &&
            Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1")
        {
            // spawns/145.json separate.levelSheet and matching legacyQuest rows.
            foreach (var (row,x,y,z,yaw) in new[]{(4100865,-332.257,-37.0154,242.573,-1.55524),
                                                  (4100866,-331.106,-37.058,246.13,-1.64517)})
                if (active.Credited?.Contains(row)!=true)
                    result.Add(new(66154,1,row,1177,"\u8725\u8734\u4eba\u7834\u58de\u8005",166,12,145,x,y,z,yaw,null,
                        "TC Level 145; legacy matching row name and level, timing inferred"));
        }
        foreach (var (id, progress) in log.Active)
        {
            if (rules.Catalog.Find(id) is not { } q || q.Step(progress.Seq) is not { } step || (!QuestRules.IsK1Step(step) && !QuestRules.RiderAmbush(q,step))) continue;
            foreach (var k in rules.EventEnemyGroup(log, q))
                if (k.Placement is { } p) result.Add(new(q.Id, step.Seq, k.EventLevelRow, k.BNpcNameId, k.Name, p.BNpcBaseId,
                    q.Level, p.TerritoryId, p.X, p.Y, p.Z, p.Yaw, null, "client-sheet Level placement; quest-level stats INFERRED"));
        }
        return result;
    });

    public QuestOutcome QuestAbandon(Operation operation, int questId) => store.Mutate(operation,
        new { kind = "quest-abandon", operation.CharacterId, questId }, state =>
    {
        var career = Own(state, operation);
        var log = LogOf(career);
        // Removing the water receipt between the two gates would strand the actor.
        if (questId==MsqRide.Lesson && MsqRide.HasLesson(career) && career.ClientTravel is {Diving:true})
            return Refuse("abandon",questId,"leave-water-first");
        if (log.Active.ContainsKey(questId) && career.ClientTravel is {} ride &&
            (questId==66541 && ride.Mounted==14 || questId==MsqRide.Delivery && ride.Mounted==MsqRide.Amaro ||
             questId==MsqRide.Lesson && ride.Mounted==MsqRide.Ray))
            ride.Mounted=0;
        return log.Active.Remove(questId) ? new QuestOutcome("abandon", questId, true, null, null, true, false, null, [])
            : Refuse("abandon", questId, "not-active");
    });

    private QuestRules QRules() => questRules ?? throw Error("quests-unavailable");

    private static ClientQuestLog LogOf(Career c) => c.ClientQuests ??= new ClientQuestLog();

    private static int OriginalClassJobId(Career c) => QuestCatalog.ClassJobIds.GetValueOrDefault(c.OriginalClass, 0);

    private QuestSnapshot Snap(Career career) => new(LogOf(career).Active.Select(a => JournalView(a.Key, a.Value)).OrderBy(e => e.Slot).ToList(),
        LogOf(career).Completed.ToList(), LogOf(career).Attuned.ToList(), Level(career, career.SelectedJobId), career.SelectedJobId,
        QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0));

    private static QuestOutcome Refuse(string op, int quest, string reason) => new(op, quest, false, reason, null, false, false, null, []);

    /// <summary>The whole log for the login batches (398 active list, 503 complete mask, 820 tracker).</summary>
    public QuestSnapshot GetQuestSnapshot(Operation operation) => store.Mutate(operation, new { kind = "quest-snapshot", operation.CharacterId }, state =>
        Snap(Own(state, operation)));

    // Host opt-in for the isolated 66110 catalog. No grants on login or repeat dialogue.
    private bool disguiseTrial;
    public void EnableDisguiseTrial() => disguiseTrial = true;

    private bool DisguiseReady(QuestDef q) =>
        disguiseTrial && q.Previous.SequenceEqual([66158]) && q.IssuerNpc == 1003929 && q.ReceiverNpc == 1005116 &&
        q.NextSeq(0) == 1 && q.NextSeq(1) == 2 && q.NextSeq(2) == 3 && q.NextSeq(3) == 255 &&
        QuestVars.Rule8(q,1) is { Kind: "shared" } row &&
        row.Targets.All(t => t.Var == "UI8AL" && t.Threshold == 5) &&
        row.Targets.Select(t => t.Id).Order().SequenceEqual([1003947,1004325,1004327,1004506,1004556]) &&
        q.Step(2)?.TargetNpcs.SequenceEqual([1004324]) == true && q.Step(3)?.TargetNpcs.SequenceEqual([1004330]) == true;

    // SubSea054_00466. Never let a missing rescue target, counter or report trade
    // turn this opt-in route into a single conversation or a free reward.
    private static bool SeverinTrialReady(QuestDef q) =>
        QuestRules.ReportTrades && q.Previous.SequenceEqual([66001]) && q.IssuerNpc==1002626 && q.ReceiverNpc==1002626 &&
        q.Steps.Select(s=>s.Seq).Order().SequenceEqual([0,1,2,3,4,5,255]) &&
        q.Step(1) is {Type:"use-emote"} first && first.EmoteIds.SequenceEqual([12]) && first.TargetNpcs.SequenceEqual([1002640]) &&
        q.Step(2) is {Type:"talk",Qty:3,TodoCounter:"UI8AL",Kills.Count:0} rescue &&
        rescue.TargetNpcs.Order().SequenceEqual([1002641,1002642,1002643]) && QuestVars.Rule8(q,2)==null &&
        q.Step(3) is {Type:"talk"} back && back.TargetNpcs.SequenceEqual([1002640]) &&
        q.Step(4) is {Type:"interact-eobj"} sack && sack.TargetEobjPlacements.SetEquals([(2001279,3929264)]) &&
        q.Step(5) is {Type:"deliver-item"} oranges && oranges.TargetNpcs.SequenceEqual([1002630]) &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1002626};

    public QuestOutcome QuestAccept(Operation operation, int questId, int npc) =>
        QuestAcceptCore(operation,questId,npc,false);

    private QuestOutcome QuestAcceptCore(Operation operation,int questId,int npc,bool leviathanSite) =>
        store.Mutate(operation,new { kind=leviathanSite ? "leviathan-accept" : "quest-accept",operation.CharacterId,questId,npc },state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("accept", questId, "unknown-quest");
        if (q.BatchRoute) return Refuse("accept", questId, "batch-site-required");
        if (q.HwJobRoute) return Refuse("accept",questId,"hw-site-required");
        var log = LogOf(career);
        if (questId==66897 && (leviathanSite || !q.OfflineLeviathan) &&
            (!leviathanSite || !LeviathanRouteReady)) return Refuse("accept",questId,"leviathan-site-required");
        if (questId==66726 && !q.OfflineMoogle && !MoogleRouteReady)
            return Refuse("accept",questId,"moogle-unavailable");
        if (q.IssuerNpc != npc) return Refuse("accept", questId, "wrong-npc");
        if (ArtisanQuestBlock(career, q) is { } artisanReason) return Refuse("accept", questId, artisanReason);
        if (IsGuildJoin(q)) return Refuse("accept", questId, "guild-join-completes-directly");
        if (OriginalSoulCrystals && OriginalJobQuestBlock(career, q, SoulPromotion(questId)) is { } jobBlock)
            return Refuse("accept", questId, jobBlock);
        // TC InstanceContentJoin=1. Interpret as three historical clears, never as active objectives.
        if (questId==65899 && (!QuestRules.PillarsReady(q) ||
            !KnownClears(career).IsSupersetOf(q.InstanceCfcIds))) return Refuse("accept",questId,"pillars-clears-required");
        // E19: sibling variants (65880 join variant / 65881 start-class variant) are both listed; only one of them may ever be taken (IC-QUEST-ALIAS)
        if (questId==69407 && q.IsTrial && log.Active.ContainsKey(66539)) return Refuse("accept",questId,"legacy-uniform-active");
        if (rules.Catalog.Aliases.TryGetValue(questId, out var sib) && sib.Any(a => log.Active.ContainsKey(a) || log.Completed.Contains(a))) return Refuse("accept", questId, "alias-taken");
        if (rules.AcceptBlock(log, q, career.SelectedJobId, Level(career, career.SelectedJobId), OriginalClassJobId(career)) is { } why) return Refuse("accept", questId, why);
        if (q.IsTrial && CompanyRescue.For(questId) is {} route && (!route.Matches(q) || !rules.Catalog.Battles.Served(q.Id) ||
            questRanges==null || !questRanges.Find(questId,route.Range).Any(r=>r is {Seq:2,EventType:QuestRangeTable.WithinRange,
                Counter:"UI8BH",Threshold:1,ServerEffect:"set-counter"} && r.Territory==route.Zone)))
            return Refuse("accept",questId,"company-rescue-unavailable");
        if (q.Id==66883 && q.IsTrial && (questRanges==null || questRanges.Find(questId,4663959).ToArray() is not
            [{Seq:2,EventType:QuestRangeTable.WithinRange,Territory:131,Counter:"UI8AL",Threshold:1,ServerEffect:"set-counter"}]))
            return Refuse("accept",questId,"inquiry-range-unavailable");
        if (q.Id==65939 && q.IsTrial && (stationField==null || log.Active.ContainsKey(65940)))
            return Refuse("accept",questId,"lighthouse-unavailable");
        if (q.Id==66002 && q.IsTrial && !SeverinTrialReady(q)) return Refuse("accept",questId,"severin-not-configured");
        bool envoy = q.Steps.Any(step => step.Type == "envoy-flight");
        if (envoy && (envoyRead is null || !EnvoyDefinition(q))) return Refuse("accept",questId,"envoy-not-configured");
        bool station = q.Steps.Any(step => step.Type == "station-proof");
        bool recovery=q.Id==66154 && q.IsTrial;
        if(recovery && (!station || !QuestRules.ReportTrades || q.Step(255)?.ReportTradeNpc!=1003929 ||
            Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")!="1"))
            return Refuse("accept",questId,"recovery-not-configured");
        if (q.Id==65905 && q.IsTrial && !RiftDuty.Configured(riftResults)) return Refuse("accept",questId,"rift-not-configured");
        if (q.Id==65902 && q.IsTrial && !TowerDuty.Configured(towerResults)) return Refuse("accept",questId,"tower-not-configured");
        if (q.Id==65620 && q.IsTrial && iceResults==null) return Refuse("accept",questId,"ice-not-configured");
        if (q.Id==65611 && snowResults==null) return Refuse("accept",questId,"snow-not-configured");
        bool camp=q.Id==66157 && q.IsTrial;
        if (camp && (!station || !CampReady)) return Refuse("accept",questId,"camp-not-configured");
        bool beacon=q.Id==66292 && q.IsTrial;
        if (beacon && !BeaconReady(q)) return Refuse("accept",questId,"beacon-not-configured");
        bool milkroot=q.Id==66246 && q.IsTrial;
        if (milkroot && !MilkrootReady(q)) return Refuse("accept",questId,"milkroot-not-configured");
        bool sylphLetter=q.Id is 66280 or 66282 && q.IsTrial;
        if (sylphLetter && !SylphLetterReady(q)) return Refuse("accept",questId,"sylph-not-configured");
        bool chase=q.Id==69410 && q.IsTrial;
        if (chase && !ChaseReady(q)) return Refuse("accept",questId,"chase-not-configured");
        bool joined=q.Id==66335 && q.IsTrial;
        if (joined && !JoinReady(q)) return Refuse("accept",questId,"join-not-configured");
        bool manor=q.Id==66337 && q.IsTrial;
        if (manor && !ManorReady(q)) return Refuse("accept",questId,"manor-not-configured");
        bool toto=q.Id==66050 && q.IsTrial;
        if (toto && !TotoReady(q)) return Refuse("accept",questId,"toto-not-configured");
        bool floating=q.Id is 66322 or 66323 && q.IsTrial;
        if (floating && !FloatingReady(q)) return Refuse("accept",questId,"floating-not-configured");
        bool wilred=q.Id==66318 && q.IsTrial;
        if (wilred && (!WilredReady(q) || !rules.Catalog.Battles.Served(q.Id))) return Refuse("accept",questId,"wilred-not-configured");
        bool ambush=q.Id is 66311 or 66314 && q.IsTrial;
        if (ambush && !AmbushReady(q)) return Refuse("accept",questId,"ambush-not-configured");
        bool pursuit=q.Id==69398 && q.IsTrial;
        if (pursuit && (!PursuitReady(q) || !rules.Catalog.Battles.Served(69398)))
            return Refuse("accept",questId,"pursuit-not-configured");
        bool survey=q.Id==66274 && q.IsTrial;
        if (survey && !SurveyReady(q)) return Refuse("accept",questId,"survey-not-configured");
        bool supply=q.Id==66255 && q.IsTrial;
        if (supply && !SupplyReady(q)) return Refuse("accept",questId,"supply-not-configured");
        if (station && !QuestRules.ForkReady(q) && !WhiteTrailReady(q) && !CrystalTheftReady(q) && !CaravanReady(q) && !CrossroadsReady(q) && !InterceptReady(q) && !MarketReady(q) && !HarriersReady(q) && !FrostReady(q) && !StrikeReady(q) && !FourthReady(q) && !UprisingReady(q) && !ScoutsReady(q) && !GatesReady(q) && ((!recovery && !camp && !milkroot && !supply && !survey && !pursuit && !toto && !sylphLetter && !beacon && !ambush && !wilred && !floating && !joined && !manor && !chase && stationRead is null) || !IsReceiptStation(q))) return Refuse("accept",questId,"station-not-configured");
        QuestRewardOutcome? outfit = null;
        if (questId == 66110)
        {
            if (!DisguiseReady(q)) return Refuse("accept",questId,"disguise-not-configured");
            var itemRules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career,itemRules,notes).Clone();
            var changes = new List<SlotChange>();
            var issued = new List<QuestRewardItemDef>();
            foreach (var id in new[] {2995,3306})
            {
                if (inv.Count(id) > 0) continue;
                var result = itemRules.Add(inv,id,1);
                if (!result.Accepted) return Refuse("accept",questId,"disguise-" + result.Reason);
                changes.AddRange(result.Changed);
                issued.Add(new(id,1));
            }
            career.ClientInventory = inv;
            outfit = new(0,0,issued,changes,career.Gil,notes);
        }
        var (p, entry) = rules.Accept(log, q, QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0));
        if (envoy) p.EnvoyAcceptance = operation.Id;
        if (station || QuestRules.TavernReady(q)) p.Station = new StationJournal(operation.Id, []);
        // The first reply must expose the same zero masks as a subsequent sync.
        if (station && questId is 66274 or 66314 or 66318 or 66322 or 66335 or 66895 or 69419 or 65610 && q.IsTrial) entry=QuestRules.View(questId,p);
        return new QuestOutcome("accept", questId, true, null, entry, false, false, outfit, [], p.Slot);
    });

    public QuestOutcome QuestTalk(Operation operation, int questId, int npc, int? expectedSeq=null) => store.Mutate(operation,
        expectedSeq is null ? (object)new { kind = "quest-talk", operation.CharacterId, questId, npc }
                            : new { kind = "quest-talk", operation.CharacterId, questId, npc, expectedSeq }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("talk", questId, "unknown-quest");
        if (q.BatchRoute) return Refuse("talk", questId, "batch-site-required");
        if (q.HwJobRoute) return Refuse("talk",questId,"hw-site-required");
        if (expectedSeq.HasValue && LogOf(career).Active.GetValueOrDefault(questId)?.Seq!=expectedSeq)
            return Refuse("talk",questId,"stale-talk");
        if (questId==70057 && LogOf(career).Active.GetValueOrDefault(questId) is {Seq:2} archon &&
            archon.Counters.GetValueOrDefault("UI8AL")!=0) return Refuse("talk",questId,"archon-counter");
        // 66057 IsQualified: ACTOR5 at SEQ_1 requires both RITEM0 and RITEM1.
        if (questId==66057 && q.IsTrial && npc==1007537 && LogOf(career).Active.GetValueOrDefault(questId)?.Seq==1 &&
            (career.ClientInventory?.Get(InvContainers.Equipped,2)?.ItemId!=6223 ||
             career.ClientInventory.Get(InvContainers.Equipped,3)?.ItemId!=6224))
            return Refuse("talk",questId,"disguise-not-equipped");
        if (questId == 66110 && LogOf(career).Active.TryGetValue(questId,out var disguise))
        {
            if (!DisguiseReady(q)) return Refuse("talk",questId,"disguise-not-configured");
            if (disguise.Seq is 1 or 3 && (career.ClientInventory?.Get(InvContainers.Equipped,3)?.ItemId != 2995 ||
                career.ClientInventory.Get(InvContainers.Equipped,6)?.ItemId != 3306))
                return Refuse("talk",questId,"disguise-not-equipped");
        }
        // ManSea009 RITEM0 is the pair awarded by 66226. Check the equipped item at the actual talk.
        if (questId==66081 && q.IsTrial && LogOf(career).Active.GetValueOrDefault(questId)?.Seq==1 &&
            (npc!=1001029 || career.ClientInventory?.Get(InvContainers.Equipped,7)?.ItemId!=3760))
            return Refuse("talk",questId,"dinner-shoes-not-equipped");
        // ManFst009_00449 IsQualified checks RITEM0 on ACTOR1 at SEQ_1.
        if (questId==65985 && q.IsTrial && npc==1000286 && LogOf(career).Active.GetValueOrDefault(questId)?.Seq==1 &&
            career.ClientInventory?.Get(InvContainers.Equipped,2)?.ItemId!=2651)
            return Refuse("talk",questId,"festival-mask-not-equipped");
        // ManWil009_00552 IsQualified: ACTOR1 at SEQ_1 requires RITEM0 equipped, not merely owned.
        if (questId == 66088 && npc == 1001821 && LogOf(career).Active.GetValueOrDefault(questId)?.Seq == 1 &&
            career.ClientInventory?.Get(InvContainers.Equipped, 8)?.ItemId != 4196)
            return Refuse("talk",questId,"quest-earring-not-equipped");
        if (q.Id==66002 && q.IsTrial && !SeverinTrialReady(q)) return Refuse("talk",questId,"severin-not-configured");
        var (ok, reason, entry) = rules.Talk(LogOf(career), q, npc);
        if(ok && q.IsTrial && q.Id==65939 && npc==1003246 && entry?.Seq==2)
        {
            var p=LogOf(career).Active[questId];
            p.Counters["UI8BH"]=1;
            entry=QuestRules.View(questId,p);
        }
        return ok ? new QuestOutcome("talk", questId, true, null, entry, false, false, null, [], entry!.Slot) : Refuse("talk", questId, reason ?? "refused");
    });

    // Offline candidate. The interaction at scene 6 fades out. Only a return
    // from the proposed continuation (scene 7) may mark this site witnessed.
    public QuestOutcome Search65956Scene(Operation op,int eobj,int instance,int eventAction,int scene) =>
        store.Mutate(op,new {kind="search65956-scene",op.CharacterId,eobj,instance,eventAction,scene},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if ((eobj,instance,eventAction,scene)!=(2005060,5607483,41,3) ||
                QRules().Catalog.Find(65956) is not {} q || !QuestRules.Search65956Ready(q) ||
                log.Completed.Contains(65956) || log.Active.GetValueOrDefault(65956) is not {Seq:1,Search65956Found:false} p ||
                p.Counters.GetValueOrDefault("UI8AL")!=0)
                return Refuse("interact",65956,"invalid-search65956-scene");
            p.Search65956Found=true;
            QuestRules.Advance(q,p);
            return new QuestOutcome("interact",65956,true,null,QuestRules.View(65956,p),false,false,null,[],p.Slot);
        });

    public QuestOutcome OathScene(Operation op,int eobj,int instance,int previousScene,int scene) =>
        store.Mutate(op,new {kind="oath-scene",op.CharacterId,eobj,instance,previousScene,scene},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if ((eobj,instance,previousScene,scene)!=(2005045,5580959,6,7) ||
                QRules().Catalog.Find(65965) is not {} q || !QuestRules.OathReady(q) ||
                log.Completed.Contains(65965) || log.Active.GetValueOrDefault(65965) is not {Seq:1,OathWitnessed:false} p)
                return Refuse("interact",65965,"invalid-oath-scene");
            p.OathWitnessed=true;
            QuestRules.Advance(q,p);
            return new QuestOutcome("interact",65965,true,null,QuestRules.View(65965,p),false,false,null,[],p.Slot);
        });

    // Scene 6 defaults to No. The positive response is a trial convention, not
    // inferred from a successful end to scene 7 or a bare conversation.
    public QuestOutcome CouncilScene(Operation op,int npc,int previousScene,int answer,int scene) =>
        store.Mutate(op,new {kind="council-confirmation",op.CharacterId,npc,previousScene,answer,scene},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if ((npc,previousScene,answer,scene)!=(1000460,6,1,7) ||
                QRules().Catalog.Find(65614) is not {} q || !QuestRules.CouncilReady(q) ||
                log.Completed.Contains(65614) || log.Active.GetValueOrDefault(65614) is not {Seq:3,CouncilConfirmed:false} p)
                return Refuse("talk",65614,"invalid-council-confirmation");
            p.CouncilConfirmed=true;
            QuestRules.Advance(q,p);
            return new QuestOutcome("talk",65614,true,null,QuestRules.View(65614,p),false,false,null,[],p.Slot);
        });

    // The territory comes from the rules host, never from the scene return payload.
    // 70058 visits 1053 twice. Include the scene identity in both the receipt
    // and the atomic journal check so a late reply cannot acknowledge either visit.
    public QuestOutcome QuestRoomArrival(Operation operation, int questId, int territory, int seq=0, int scene=0) => store.Mutate(operation,
        questId is 70057 or 70058 ? (object)new { kind = "quest-room-arrival", operation.CharacterId, questId, territory, seq, scene }
                       : new { kind = "quest-room-arrival", operation.CharacterId, questId, territory }, state =>
    {
        var career=Own(state,operation);
        RequireOutsideRunOrField(state,career);
        var log=LogOf(career);
        if (QRules().Catalog.Find(questId) is not {IsTrial:true} q ||
            !log.Active.TryGetValue(questId,out var p) ||
            (questId,territory,p.Seq) is not ((66053,212,2) or (66488,132,4) or (66055,130,3) or (66057,130,6) or (70057,140,4) or (70058,1053,3 or 5) or (70058,212,7)) ||
            (questId==70057 && (seq,scene)!=(4,11)) ||
            (questId==70058 && (seq!=p.Seq || (seq,scene) is not ((3,10) or (5,19) or (7,30)))) ||
            q.Step(p.Seq) is not {Type:"enter-area"} step || step.ArrivalTerritory!=territory)
            return Refuse("room-arrival",questId,"wrong-room-or-stage");
        QuestRules.Advance(q,p);
        var entry=QuestRules.View(questId,p);
        return new QuestOutcome("room-arrival",questId,true,null,entry,false,false,null,[],entry.Slot);
    });

    /// <summary>E24: EObj / location objective (QuestRules.Interact). Receipted like every other quest op.</summary>
    public QuestOutcome QuestInteract(Operation operation, int questId, int eobj, int instance = 0, int action = 0, int eventItem = 0) => store.Mutate(operation,
        eventItem==0 ? (object)new { kind = "quest-interact", operation.CharacterId, questId, eobj, instance, action }
                     : new { kind = "quest-interact", operation.CharacterId, questId, eobj, instance, action, eventItem }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("interact", questId, "unknown-quest");
        if (q.BatchRoute) return Refuse("interact", questId, "batch-site-required");
        if (q.HwJobRoute) return Refuse("interact",questId,"hw-site-required");
        if(stationField!=null && questId==65939)return Refuse("interact",questId,"station-proof-required");
        if (q.Id==66002 && q.IsTrial && (!SeverinTrialReady(q) ||
            (LogOf(career).Active.GetValueOrDefault(questId)?.Seq,eobj,instance,action,eventItem)!=(4,2001279,3929264,0,0)))
            return Refuse("interact",questId,"wrong-orange-sack");
        var (ok, reason, entry) = rules.Interact(LogOf(career), q, eobj, instance, action, eventItem);
        if (ok && q.Id==66002 && q.IsTrial)
        {
            var p=LogOf(career).Active[questId];
            p.Counters["UI8BH"]=1;
            p.Counters["UI8BL"]=0;
            entry=QuestRules.View(questId,p);
        }
        return ok ? new QuestOutcome("interact", questId, true, null, entry, false, false, null, [], entry!.Slot) : Refuse("interact", questId, reason ?? "refused");
    });

    /// <summary>E25-D K1: an event enemy of the quest (spawned by the front from its TC Level row) died (QuestRules.EventEnemyKilled). Receipted
    /// like every other quest op; the step advances when the whole group is dead.</summary>
    public QuestOutcome QuestEventEnemyKill(Operation operation, int questId, int levelRow, int bnpcNameId) => store.Mutate(operation,
        new { kind = "quest-event-enemy-kill", operation.CharacterId, questId, levelRow, bnpcNameId }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("event-enemy-kill", questId, "unknown-quest");
        if (q.BatchRoute) return Refuse("event-enemy-kill", questId, "batch-site-required");
        if (q.HwJobRoute) return Refuse("event-enemy-kill",questId,"hw-site-required");
        var (ok, reason, entry) = rules.EventEnemyKilled(LogOf(career), q, levelRow, bnpcNameId);
        return ok ? new QuestOutcome("event-enemy-kill", questId, true, null, entry, false, false, null, [], entry!.Slot) : Refuse("event-enemy-kill", questId, reason ?? "refused");
    });

    /// <summary>E25-D: the uncredited event enemies of the quest's current step (Level row, BNpcName, TC name) for the front to spawn.</summary>
    public List<QuestEventEnemyView> QuestEventEnemies(Operation operation, int questId) => store.Mutate(operation, new { kind = "quest-event-enemies", operation.CharacterId, questId }, state =>
    {
        var rules = QRules();
        return rules.Catalog.Find(questId) is { } q
            ? rules.EventEnemyGroup(LogOf(Own(state, operation)), q).Select(k => new QuestEventEnemyView(k.EventLevelRow, k.BNpcNameId, k.Name)).ToList() : [];
    });

    /// <summary>E25-B: use-emote objective (QuestRules.Emote).</summary>
    public QuestOutcome QuestEmote(Operation operation, int questId, int npc, int emote) => store.Mutate(operation, new { kind = "quest-emote", operation.CharacterId, questId, npc, emote }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("emote", questId, "unknown-quest");
        if (q.BatchRoute) return Refuse("emote", questId, "batch-site-required");
        if (q.HwJobRoute) return Refuse("emote",questId,"hw-site-required");
        // 66540 seq 1: EQUIP_CHECK_HEAD and EQUIP_CHECK_BODY apply at the moment of the salute.
        if (((questId == 66540 && LogOf(career).Active.GetValueOrDefault(questId)?.Seq == 1) ||
             (questId == 66057 && q.IsTrial && LogOf(career).Active.GetValueOrDefault(questId)?.Seq is 2 or 3)) &&
            (career.ClientInventory?.Get(InvContainers.Equipped, 2)?.ItemId != 6223 ||
             career.ClientInventory.Get(InvContainers.Equipped, 3)?.ItemId != 6224))
            return Refuse("emote", questId, "disguise-not-equipped");
        var (ok, reason, entry) = rules.Emote(LogOf(career), q, npc, emote);
        return ok ? new QuestOutcome("emote", questId, true, null, entry, false, false, null, [], entry!.Slot) : Refuse("emote", questId, reason ?? "refused");
    });

    public QuestOutcome WilredVictory(Operation operation,int battle,int launch,int territory,int npc,int site) =>
        store.Mutate(operation,new {kind="wilred-victory",operation.CharacterId,battle,launch,territory,npc,site},state =>
    {
        var career=Own(state,operation);
        var rules=QRules();
        if ((battle,launch,territory,npc,site)!=(58,146,306,1006230,4253834) ||
            rules.Catalog.Find(66318) is not {} q || !WilredReady(q) || !rules.Catalog.Battles.Served(66318))
            return Refuse("battle-result",66318,"wrong-wilred-instance");
        var (ok,reason,entry)=rules.BattleResult(LogOf(career),q,battle,true);
        return ok ? new QuestOutcome("battle-result",66318,true,null,entry,false,false,null,[],entry!.Slot)
                  : Refuse("battle-result",66318,reason ?? "refused");
    });

    public QuestOutcome PursuitVictory(Operation operation,int battle,int launch,int territory,int npc,int site) =>
        store.Mutate(operation,new {kind="pursuit-victory",operation.CharacterId,battle,launch,territory,npc,site},state =>
    {
        var career=Own(state,operation);
        var rules=QRules();
        if ((battle,launch,territory,npc,site)!=(13,153,232,1006203,4250774) ||
            rules.Catalog.Find(69398) is not {} q || !PursuitReady(q) || !rules.Catalog.Battles.Served(69398))
            return Refuse("battle-result",69398,"wrong-pursuit-instance");
        var (ok,reason,entry)=rules.BattleResult(LogOf(career),q,battle,true);
        return ok ? new QuestOutcome("battle-result",69398,true,null,entry,false,false,null,[],entry!.Slot)
                  : Refuse("battle-result",69398,reason ?? "refused");
    });

    public QuestOutcome ClaxioVictory(Operation operation,int battle,int launch,int territory,int npc,int site) =>
        store.Mutate(operation,new {kind="claxio-victory",operation.CharacterId,battle,launch,territory,npc,site},state =>
    {
        var career=Own(state,operation);
        var rules=QRules();
        if ((battle,launch,territory,npc,site)!=(57,152,303,1002998,3853930) ||
            rules.Catalog.Find(66260) is not {IsTrial:true} q || !rules.Catalog.Battles.Served(66260))
            return Refuse("battle-result",66260,"wrong-claxio-instance");
        var (ok,reason,entry)=rules.BattleResult(LogOf(career),q,battle,true);
        return ok ? new QuestOutcome("battle-result",66260,true,null,entry,false,false,null,[],entry!.Slot)
                  : Refuse("battle-result",66260,reason ?? "refused");
    });

    public QuestOutcome CompanyVictory(Operation operation,int id,int battle,int launch,int territory,int npc,int site) =>
        store.Mutate(operation,new {kind="company-victory",operation.CharacterId,id,battle,launch,territory,npc,site},state =>
    {
        var career=Own(state,operation);
        var rules=QRules();
        if (CompanyRescue.For(id) is not {} route || (battle,launch,territory,npc,site)!=(route.Battle,route.Zone,route.Arena,route.Crew,route.Site) ||
            rules.Catalog.Find(id) is not {} q || !route.Matches(q) || !rules.Catalog.Battles.Served(id))
            return Refuse("battle-result",id,"wrong-company-instance");
        var (ok,reason,entry)=rules.BattleResult(LogOf(career),q,battle,true);
        return ok ? new QuestOutcome("battle-result",id,true,null,entry,false,false,null,[],entry!.Slot)
                  : Refuse("battle-result",id,reason ?? "refused");
    });

    public QuestOutcome LimsaInstanceVictory(Operation operation,int id,int battle,int launch,int territory,int npc,int site) =>
        store.Mutate(operation,new {kind="limsa-instance-victory",operation.CharacterId,id,battle,launch,territory,npc,site},state =>
    {
        var log=LogOf(Own(state,operation));
        var rules=QRules();
        if ((id,battle,launch,territory,npc,site) is not ((65950,24,135,249,1002237,3766655) or (66080,36,138,280,1003283,4102420)) ||
            rules.Catalog.Find(id) is not {IsTrial:true} q || !rules.Catalog.Battles.Served(id))
            return Refuse("battle-result",id,"wrong-limsa-instance");
        var (ok,reason,entry)=rules.BattleResult(log,q,battle,true);
        return ok ? new QuestOutcome("battle-result",id,true,null,entry,false,false,null,[],entry!.Slot)
                  : Refuse("battle-result",id,reason ?? "refused");
    });

    public QuestOutcome BetrayalVictory(Operation operation,int battle,int launch,int territory,int npc,int site) =>
        store.Mutate(operation,new {kind="betrayal-victory",operation.CharacterId,battle,launch,territory,npc,site},state =>
    {
        const int id=66005;
        var log=LogOf(Own(state,operation));
        var catalog=QRules().Catalog;
        if ((battle,launch,territory,npc,site)!=(29,134,272,1002647,3949674) ||
            catalog.Find(id) is not {IsTrial:true} q || !catalog.Battles.Served(id) ||
            !log.Active.TryGetValue(id,out var p) || p.Seq!=4 ||
            q.Step(4) is not {Type:"talk",TargetNpcs:[1002647]} || q.NextSeq(4)!=5 ||
            q.Step(5) is not {Type:"quest-battle",QuestBattleId:29} || q.NextSeq(5)!=6 ||
            q.Step(6) is not {Type:"talk",TargetNpcs:[1002626]} || q.NextSeq(6)!=7 ||
            q.Step(7) is not {Type:"talk",TargetNpcs:[1002626]} || q.NextSeq(7)!=255)
            return Refuse("battle-result",id,"wrong-betrayal-instance");
        QuestRules.Advance(q,p);
        QuestRules.Advance(q,p);
        var entry=QuestRules.View(id,p);
        return new QuestOutcome("battle-result",id,true,null,entry,false,false,null,[],entry.Slot);
    });

    // QB35: the stele and the victory belong to a single instance result.
    // Never persist the internal battle step or reward an abandoned quest.
    public QuestOutcome SteleVictory(Operation operation,int battle,int launch,int territory,int eobj,int site) =>
        store.Mutate(operation,new {kind="stele-victory",operation.CharacterId,battle,launch,territory,eobj,site},state =>
    {
        const int id=66079;
        var log=LogOf(Own(state,operation));
        var catalog=QRules().Catalog;
        if ((battle,launch,territory,eobj,site)!=(35,134,252,2001582,4081044) ||
            catalog.Find(id) is not { } q || !catalog.Battles.Served(id) ||
            !log.Active.TryGetValue(id,out var p) || p.Seq!=1 ||
            q.Step(1) is not {Type:"interact-eobj"} prompt || !prompt.TargetEobjPlacements.Contains((eobj,site)) ||
            q.NextSeq(1)!=2 || q.Step(2) is not {Type:"quest-battle",QuestBattleId:35} ||
            q.NextSeq(2)!=255 || q.Step(255) is not {Type:"report"})
            return Refuse("battle-result",id,"wrong-stele-instance");
        QuestRules.Advance(q,p);
        QuestRules.Advance(q,p);
        var entry=QuestRules.View(id,p);
        return new QuestOutcome("battle-result",id,true,null,entry,false,false,null,[],entry.Slot);
    });

    // Keep the object prompt and battle listener in one receipt. Sequence 2 has no standalone entry.
    public QuestOutcome ForestVictory(Operation operation,int battle,int launch,int territory,int eobj,int site) =>
        store.Mutate(operation,new {kind="forest-victory",operation.CharacterId,battle,launch,territory,eobj,site},state =>
    {
        const int id=65981;
        var log=LogOf(Own(state,operation));
        var catalog=QRules().Catalog;
        if ((battle,launch,territory,eobj,site)!=(11,148,233,2000953,3802075) ||
            catalog.Find(id) is not {IsTrial:true} q || !catalog.Battles.Served(id) ||
            !QuestRules.ReportTrades || !QuestVars.On || !QuestVars.SeedOn ||
            !QuestBattlePrompt.ForestObjects || !log.Active.TryGetValue(id,out var p) || p.Seq!=1 ||
            q.Step(1) is not {Type:"interact-eobj"} prompt || !prompt.TargetEobjPlacements.Contains((eobj,site)) ||
            q.NextSeq(1)!=2 || q.Step(2) is not {Type:"quest-battle",QuestBattleId:11} ||
            q.NextSeq(2)!=3 || q.Step(3) is not {Type:"interact-eobj"} recovery ||
            !recovery.TargetEobjPlacements.Contains((2001194,4202446)) || q.NextSeq(3)!=255 ||
            q.Step(255) is not {Type:"report",ReportTradeNpc:1000421})
            return Refuse("battle-result",id,"wrong-forest-instance");
        QuestRules.Advance(q,p);
        QuestRules.Advance(q,p);
        var entry=QuestRules.View(id,p);
        return new QuestOutcome("battle-result",id,true,null,entry,false,false,null,[],entry.Slot);
    });

    public QuestOutcome IfritVictory(Operation operation,int battle,int launch,int territory,int eobj,int site) =>
        store.Mutate(operation,new {kind="ifrit-victory",operation.CharacterId,battle,launch,territory,eobj,site},state =>
    {
        var career=Own(state,operation);
        var rules=QRules();
        if ((battle,launch,territory,eobj,site)!=(45,145,275,2001592,4092602) ||
            rules.Catalog.Find(65879) is not {IsTrial:true} q || !rules.Catalog.ServedFor(q,"instance-duty"))
            return Refuse("battle-result",65879,"wrong-ifrit-instance");
        var (ok,reason,entry)=rules.BattleResult(LogOf(career),q,battle,true);
        return ok ? new QuestOutcome("battle-result",65879,true,null,entry,false,false,null,[],entry!.Slot)
                  : Refuse("battle-result",65879,reason ?? "refused");
    });

    // QB44: only the instance host carries the checked city placement through to victory.
    public QuestOutcome CopperbellVictory(Operation operation,int battle,int launch,int territory,int npc,int site) =>
        store.Mutate(operation,new {kind="copperbell-victory",operation.CharacterId,battle,launch,territory,npc,site},state =>
    {
        var career=Own(state,operation);
        var rules=QRules();
        if ((battle,launch,territory,npc,site)!=(44,130,274,1004621,4088929) ||
            rules.Catalog.Find(66196) is not {IsTrial:true} q)
            return Refuse("battle-result",66196,"wrong-copperbell-instance");
        var (ok,reason,entry)=rules.BattleResult(LogOf(career),q,battle,true);
        return ok ? new QuestOutcome("battle-result",66196,true,null,entry,false,false,null,[],entry!.Slot)
                  : Refuse("battle-result",66196,reason ?? "refused");
    });

    /// <summary>E25-B: quest battle result (QuestRules.BattleResult). Called by the quest-battle host when the battle ends; not refused inside a
    /// run because the battle itself is a run-like instance (the rules-side state is QuestBattleRun).</summary>
    public QuestOutcome QuestBattleResult(Operation operation, int questId, int questBattleId, bool won) => store.Mutate(operation,
        new { kind = "quest-battle-result", operation.CharacterId, questId, questBattleId, won }, state =>
    {
        var career = Own(state, operation);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("battle-result", questId, "unknown-quest");
        if (q.BatchRoute) return Refuse("battle-result", questId, "batch-site-required");
        if (q.HwJobRoute) return Refuse("battle-result",questId,"hw-site-required");
        if (questId is 65950 or 66080 or 66196 or 65879 or 66216 or 66217 or 66218 or 66260 or 66318 or 69398 && q.IsTrial) return Refuse("battle-result",questId,"instance-result-required");
        var (ok, reason, entry) = rules.BattleResult(LogOf(career), q, questBattleId, won);
        return ok ? new QuestOutcome("battle-result", questId, true, null, entry, false, false, null, [], entry!.Slot)
                  : new QuestOutcome("battle-result", questId, false, reason ?? "refused", entry, false, false, null, []);
    });

    // The bridge and direct rules calls must agree on the first three dungeon clears.
    public static string? OpeningClearError(int cfc, DutySession? session)
    {
        var (territory,quest,name,site,basis,reason)=cfc switch
        {
            4=>(1036,65781,1206,3978771,417,"sastasha-clear-required"),
            2=>(1037,66213,73,1332316,76,"tam-tara-clear-required"),
            3=>(1038,66196,101,2790304,112,"copperbell-clear-required"),
            _=>throw new ArgumentOutOfRangeException(nameof(cfc))
        };
        return session is {Phase:DutyPhase.Cleared} && session.Duty.Cfc==cfc &&
            session.Duty.Territory==territory && session.Duty.UnlockQuest==quest &&
            session.BossesDown.Contains(name) && session.Duty.Bosses.Any(b=>b.Role=="final" &&
                b.BNpcNameId==name && b.RequiredSpawn==(site,basis)) ? null : reason;
    }

    /// <summary>E25-B: a duty (ContentFinderCondition) was cleared; every quest waiting on it at an instance-entry step advances (QuestRules.DutyCleared).
    /// The result lists the updated entries; Accepted is false only when no quest waited.</summary>
    public QuestOutcome QuestDutyCleared(Operation operation, int cfcId, DutySession? session=null) => store.Mutate(operation, new { kind = "quest-duty-cleared", operation.CharacterId, cfcId }, state =>
    {
        var career = Own(state, operation);
        if (cfcId is 2 or 3 or 4 && OpeningClearError(cfcId,session) is { } error)
            return Refuse("duty-cleared",cfcId switch {4=>65781,2=>66213,_=>66196},error);
        if (cfcId==6 && QRules().Catalog.Find(66337) is {IsTrial:true} manor &&
            (!ManorReady(manor) || LogOf(career).Active.GetValueOrDefault(66337) is not {Seq:2} manorWaiting ||
             !ManorClear(manorWaiting,session)))
            return Refuse("duty-cleared",66337,"manor-clear-required");
        if (cfcId==1 && QRules().Catalog.Find(66050) is {IsTrial:true} toto &&
            (!TotoReady(toto) || LogOf(career).Active.GetValueOrDefault(66050) is not {Seq:2} waiting ||
             !TotoClear(waiting,session)))
            return Refuse("duty-cleared",66050,"toto-clear-required");
        if (cfcId==56 && QRules().Catalog.Find(65879) is {IsTrial:true} &&
            (session is not {Phase:DutyPhase.Cleared,Duty.Cfc:56,Duty.Territory:1045,Duty.UnlockQuest:65879,
                Duty.Bosses:[{Role:"final",BNpcNameId:1185,RequiredSpawn:(4126276,207)}]} || !session.BossesDown.Contains(1185)))
            return Refuse("duty-cleared",65879,"ifrit-clear-required");
        var moved = QRules().DutyCleared(LogOf(career), cfcId);
        // Only the placement-checked, registered session above can leave this
        // receipt. Persist it atomically with the transition from 2 to 3.
        if (cfcId==6 && QRules().Catalog.Find(66337)?.IsTrial==true &&
            moved.Any(m=>m.QuestId==66337 && m.Entry.Seq==3))
            LogOf(career).Active[66337].ManorCleared=true;
        if (cfcId==1 && QRules().Catalog.Find(66050)?.IsTrial==true &&
            moved.Any(m=>m.QuestId==66050 && m.Entry.Seq==3))
            LogOf(career).Active[66050].TotoCleared=true;
        return new QuestOutcome("duty-cleared", moved.Count > 0 ? moved[0].QuestId : 0, moved.Count > 0, moved.Count > 0 ? null : "no-quest-waits", null, false, false, null,
            moved.Select(m => m.Entry).ToList());
    });

    // Scene 9 confirms a one-item trade. Credit only after scene 10 has returned.
    public QuestOutcome CrateTrade(Operation operation,int npc,int item,int count,int previousScene,int scene,int result) =>
        store.Mutate(operation,new {kind="crate-trade",operation.CharacterId,npc,item,count,previousScene,scene,result},state =>
        {
            var career=Own(state,operation);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if ((npc,item,count,previousScene,scene,result)!=(1010850,2001498,1,9,10,1) ||
                QRules().Catalog.Find(65901) is not {} q || !QuestRules.CrateReady(q) || log.Completed.Contains(65901) ||
                log.Active.GetValueOrDefault(65901) is not {Seq:2,CrateDelivered:false} p ||
                p.Counters.GetValueOrDefault("UI8BH")!=1) return Refuse("hand-over",65901,"invalid-crate-delivery");
            p.Counters["UI8BH"]=0;
            p.CrateDelivered=true;
            QuestRules.Advance(q,p);
            return new QuestOutcome("hand-over",65901,true,null,QuestRules.View(65901,p),false,false,null,[],p.Slot);
        });

    /// <summary>E16: hand-over step (QuestRules.HandOver). Receipted like every other quest op.</summary>
    // The two deliveries have different item identities. Preserve the original
    // three-argument operation and its replay key for all other quests.
    public QuestOutcome QuestHandOver(Operation operation,int questId,int npc,int eventItem) =>
        store.Mutate(operation,new {kind=questId==65962?"banquet-bottle":questId==65906?"flowers-delivery":questId==65610?"strike-delivery":questId==66996?"uniform-delivery":questId==66898?"underground-delivery":"inquiry-delivery",operation.CharacterId,questId,npc,eventItem},state =>
        {
            var career=Own(state,operation);
            RequireOutsideRunOrField(state,career);
            var rules=QRules();
            if (rules.Catalog.Find(questId) is not {} q ||
                !(questId is 66883 or 66996 or 65610 or 65962 && q.IsTrial || questId==65906 && QuestRules.FlowersEnabled || questId==66898 && QuestRules.UndergroundOn))
                return Refuse("hand-over",questId,"not-inquiry");
            var (ok,reason,entry)=rules.HandOver(LogOf(career),q,npc,eventItem);
            return ok ? new QuestOutcome("hand-over",questId,true,null,entry,false,false,null,[],entry!.Slot)
                      : Refuse("hand-over",questId,reason ?? "refused");
        });

    public QuestOutcome QuestHandOver(Operation operation, int questId, int npc,
        QuestRules.EventItemReceipt? receipt=null) => store.Mutate(operation,
        receipt==null ? (object)new { kind = "quest-hand-over", operation.CharacterId, questId, npc }
                      : new { kind = "quest-hand-over", operation.CharacterId, questId, npc, receipt }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("hand-over", questId, "unknown-quest");
        if (q.BatchRoute) return Refuse("hand-over", questId, "batch-site-required");
        if (q.HwJobRoute) return Refuse("hand-over",questId,"hw-site-required");
        if(stationField!=null && questId==65939)return Refuse("hand-over",questId,"station-proof-required");
        if (q.Id==66002 && q.IsTrial)
        {
            if (!SeverinTrialReady(q) || !LogOf(career).Active.TryGetValue(questId,out var p) ||
                !((p.Seq==5 && npc==1002630 && p.Counters.GetValueOrDefault("UI8BH")==1) ||
                  (p.Seq==255 && npc==1002626 && p.Counters.GetValueOrDefault("UI8BL")==1)))
                return Refuse("hand-over",questId,"wrong-severin-trade");
        }
        var (ok, reason, entry) = rules.HandOver(LogOf(career), q, npc, receipt:receipt);
        // Keep the coin pouch visible until the reward commits. Cancelling the reward
        // and repeating the farm trade must be idempotent even across a reload.
        if (ok && q.Id==66002 && q.IsTrial && npc==1002630)
        {
            var p=LogOf(career).Active[questId];
            p.Counters["UI8BH"]=0;
            p.Counters["UI8BL"]=1;
            entry=QuestRules.View(questId,p);
        }
        var outcome = ok ? new QuestOutcome("hand-over", questId, true, null, entry, false, false, null, [], entry!.Slot) : Refuse("hand-over", questId, reason ?? "refused");
        // E27-handover (OF_QUEST_TRADE_MULTI=1 only): the NPCs credited so far, so the front can finish a repeated talk without the trade window
        return q.Trade is not null && TradeMulti.On ? outcome with { TradeDone = TradeMulti.Done(q, LogOf(career).Active.GetValueOrDefault(questId)) } : outcome;
    });

    /// <summary>E27-handover: the quest has a per-npc trade row (trade-multi.json), so the legacy early-completing hand-over must never serve it.</summary>
    public bool TradeMultiHandles(int questId) => questRules?.Catalog.Find(questId) is { } q && TradeMulti.Handles(q);

    /// <summary>
    /// Turn-in. Everything or nothing: the rewards are first applied to a copy of the inventory (gil, fixed items, the chosen optional item); if it does
    /// not fit nothing changes and the answer is a refusal "reward-bag-full". Experience (IC-QEXP-1, implementation_choice: ToNext(level) x ExpFactor / 1000,
    /// to the selected job's track; the sheet gives only ExpFactor) is paid only when the quest id was not already in Career.RewardedQuestIds (the older
    /// StoryQuests paid marker), so a quest paid by the rules route is never paid twice.
    /// </summary>
    public QuestOutcome QuestComplete(Operation operation, int questId, int npc, int choice) =>
        QuestCompleteCore(operation,questId,npc,choice,false);

    // Scene 15 plays cutscene 620. Only the following reward scene can settle it.
    public QuestOutcome ScholarReport(Operation operation,int npc,int previousScene,int scene,int choice) =>
        (npc,previousScene,scene,choice)==(1010147,15,16,-1)
            ? QuestCompleteCore(operation,65618,npc,choice,true)
            : Refuse("complete",65618,"invalid-scholar-report");

    public QuestOutcome MarshalReport(Operation operation,int npc,int previousScene,int scene,int choice,int[] response) =>
        (npc,previousScene,scene,choice)==(1010063,11,12,-1) && response is [1,0]
            ? QuestCompleteCore(operation,65624,npc,choice,false,true)
            : Refuse("complete",65624,"invalid-marshal-report");

    private QuestOutcome QuestCompleteCore(Operation operation,int questId,int npc,int choice,bool scholarReport,bool marshalReport=false,
        IReadOnlyList<ArtisanSelection>? artisanItems = null,QuestRules.EventItemReceipt? parcel=null,
        MsqBatchRoute? batch=null,bool moogleReport=false,bool leviathanReport=false,
        (MsqBatchCatalog Catalog, MsqWaitTicket? Ticket)? batchWait=null) => store.Mutate(operation,
        leviathanReport ? (object)new { kind = "leviathan-report", operation.CharacterId, questId, npc, choice } :
        moogleReport ? (object)new { kind = "moogle-report", operation.CharacterId, questId, npc, choice } :
        batch != null ? (object)new { kind = "batch-complete", operation.CharacterId, questId, npc, choice } :
        parcel != null ? (object)new { kind = "expansion-parcel", operation.CharacterId, questId, npc, choice, parcel } :
        artisanItems != null ? (object)new { kind = "artisan-hand-in", operation.CharacterId, questId, npc, choice, artisanItems } :
        new { kind = marshalReport ? "marshal-report" : scholarReport ? "scholar-report" : "quest-complete", operation.CharacterId, questId, npc, choice }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("complete", questId, "unknown-quest");
        var log = LogOf(career);
        if (q.HwJobRoute && (choice!=-1 || !HwProof(operation,career,q,255,npc,out _)))
            return Refuse("complete",questId,"hw-report-proof-required");
        TravelMount? earnedMount = null;
        if (q.BatchRoute || batch != null)
        {
            if (batch == null || !q.BatchRoute || !ReferenceEquals(q,batch.Definition) ||
                batch.Steps[^1] is not { Seq:255, Op:"complete", Block:"", Sites.Count:1 })
                return Refuse("complete",questId,"batch-site-required");
            if (BatchProgressBlock(career, q, 255) is { } reportBlock)
                return Refuse("complete",questId,reportBlock);
            if (questId==MsqRide.Lesson && (!MsqRide.WaterEnabled || log.Active[questId].BatchRideLeg!=2 ||
                career.ClientTravel is not {Mounted:0,Swimming:false,Diving:false,Flying:false}))
                return Refuse("complete",questId,"batch-ride-report");
            // Check the elapsed interaction against the same career that will receive the reward.
            if (batch.Steps[^1].Sites[0] is { EventAction:>0 } timedSite)
            {
                if (batchWait is not {} wait || wait.Ticket is not {} ticket)
                    return Refuse("complete",questId,"batch-wait-stale");
                if (ticket.Consume(operation,career.SelectedJobId,wait.Catalog,questId,255,timedSite) is {} issue)
                    return Refuse("complete",questId,issue);
            }
            if(questId is 69957 or 68844 && (log.Active[questId].WildCredits is not {Count:1} captured ||
                captured.GetValueOrDefault(questId==69957?2003233:2002535)!=2 ||
                log.Active[questId].Counters.GetValueOrDefault("UI8BH")!=2))
                return Refuse("complete",questId,"batch-capture-required");
            if (batch.Steps[^2].Objectives is {} wanted &&
                (!log.Active.TryGetValue(questId,out var proof) || !ValidWild(proof,wanted,true)))
                return Refuse("complete",questId,"batch-field-receipt-required");
            if (BatchCurrentUnavailable(questId)) return Refuse("complete",questId,"batch-reward-table-missing");
            // HeaVna706 MOUNT0. Do not mark the quest paid if its mount cannot be projected.
            if (questId == 67204 && (travelCatalog == null ||
                !travelCatalog.Mounts.TryGetValue(50, out earnedMount) ||
                earnedMount is not { Id:50, Eligible:true, Order:35, CanFly:true }))
                return Refuse("complete",questId,"batch-mount-unavailable");
            int options = q.Rewards.OptionalItems.Count;
            if (options == 0 ? choice != -1 : choice < 0 || choice >= options)
                return Refuse("complete",questId,"bad-reward-choice");
        }
        if (q.Id==ExpansionField.Supply && parcel is not { Seq:255, Item:2001572, Quantity:3 })
            return Refuse("complete",questId,"expansion-parcel-required");
        if (q.Id==66897 && (leviathanReport || !q.OfflineLeviathan && !q.BatchRoute ||
                log.Active.GetValueOrDefault(66897)?.LeviathanRoute==true) &&
            (!leviathanReport || !LeviathanRouteReady || choice!=-1 || career.RewardedQuestIds.Contains(66897)))
            return Refuse("complete",66897,"leviathan-report-required");
        if (q.Id==66726 && (moogleReport || !q.OfflineMoogle || log.Active.GetValueOrDefault(66726)?.MoogleRoute==true) &&
            (!moogleReport || !MoogleRouteReady || !MoogleDuty.Configured(moogleResults) || choice!=-1))
            return Refuse("complete",66726,"moogle-scene-required");
        if (q.Id==65624 && !marshalReport) return Refuse("complete",65624,"marshal-scene-required");
        if (q.Id==65618 && (q.IsTrial || scholarReport) && (!scholarReport || !QuestRules.ScholarReady(q)))
            return Refuse("complete",65618,"scholar-scene-required");
        if (ArtisanQuestBlock(career, q) is { } artisanReason) return Refuse("complete", questId, artisanReason);
        if (IsGuildJoin(q)) return GuildJoin(career, rules, q, npc);
        if (q.Id==66110 && !DisguiseReady(q)) return Refuse("complete",questId,"disguise-not-configured");
        if (q.Id==66002 && q.IsTrial && !SeverinTrialReady(q)) return Refuse("complete",questId,"severin-not-configured");
        if (rules.CompleteBlock(log, q, npc) is { } why) return Refuse("complete", questId, why);
        var qualification = PrepareOptionalQualification(operation,career,q,npc,choice,EntryReviewed);
        var promotion = OriginalSoulCrystals ? SoulPromotion(questId) : null;
        if (OriginalSoulCrystals && OriginalJobQuestBlock(career, q, promotion) is { } jobBlock)
            return Refuse("complete", questId, jobBlock);
        var optional = q.Rewards.OptionalItems;
        // IC-Q-CHOICE-1 (implementation_choice): the reward scene's return carries either a 0-based index or the chosen item id (the reference emulator is
        // not confirmed to use either); both are accepted. Item ids never fall in the index range of 0..count-1 for these quests.
        var pick = optional.Count == 0 ? -1 : choice >= 0 && choice < optional.Count ? choice : optional.ToList().FindIndex(i => i.ItemId == choice);
        if (optional.Count > 0 && pick < 0) return Refuse("complete", questId, "bad-reward-choice");
        var notes = new List<string>();
        var itemRules = ItemRules();
        var inv = InventoryOf(career, itemRules, notes).Clone();
        var changed = new Dictionary<(int, int), SlotChange>();
        var granted = new List<QuestRewardItemDef>();
        void Merge(InventoryResult r) { foreach (var c in r.Changed) changed[(c.Container, c.Slot)] = c; }
        var paid = career.RewardedQuestIds.Contains(questId);
        if (StageArtisanPayment(q, inv, changed, itemRules, artisanItems) is { } paymentFailure)
            return Refuse("complete", questId, paymentFailure);
        if (UnlockRouteTrials.Settle(q, log, paid, inv, changed, itemRules) is { } blocked)
            return Refuse("complete", questId, blocked);
        if (!paid && q.Rewards.Gil > 0)
        {
            var g = itemRules.ChangeGil(inv, q.Rewards.Gil);
            if (!g.Accepted) return Refuse("complete", questId, "reward-" + g.Reason);
            Merge(g);
        }
        if (!paid)
        {
            foreach (var it in q.Rewards.Items.Concat(pick >= 0 ? [optional[pick]] : []))
            {
                if (q.IsTrial && q.Id is 67117 or 67118 &&
                    (itemRules.Items.Find(it.ItemId) is not {} gear || (it.Hq && !gear.CanHq)))
                    return Refuse("complete", questId, "hw-reward-unavailable");
                if (itemRules.Items.Find(it.ItemId) is null)
                {
                    if (q.BatchRoute) return Refuse("complete",questId,"batch-reward-unavailable");
                    notes.Add($"reward item {it.ItemId} is not in items.json: skipped"); continue;
                }
                var r = itemRules.Add(inv, it.ItemId, it.Count, it.Hq);
                if (!r.Accepted) return Refuse("complete", questId, "reward-" + r.Reason);
                if (artisanItems != null && !TryStampArtisanReward(questId, it.ItemId, inv, r))
                    return Refuse("complete", questId, "artisan-stain-mismatch");
                Merge(r); granted.Add(it);
            }
        }
        // QuestRewardOther may name the crystal outside the normal item list. Do not duplicate a listed reward.
        if (promotion != null && inv.Count(promotion.SoulCrystalItemId) == 0)
        {
            if (paid || itemRules.Items.Find(promotion.SoulCrystalItemId) is not { } stone || !stone.Slots.Contains(13))
                return Refuse("complete", questId, "promotion-crystal-missing");
            var added = itemRules.Add(inv, stone.Id, 1);
            if (!added.Accepted) return Refuse("complete", questId, "reward-" + added.Reason);
            Merge(added);
            granted.Add(new QuestRewardItemDef(stone.Id, 1));
        }
        long exp = 0;
        if (!paid)
        {
            var track = catalog.ProgressionTrack(career.SelectedJobId);
            var lvlNow = Level(career, career.SelectedJobId);
            exp = rules.Catalog.QuestExp is { } qx && Environment.GetEnvironmentVariable("OF_QUEST_EXP_V0") != "1"
                ? qx.Career(q.Rewards.ExpFactor, q.Level, lvlNow, CareerExperienceToNext(lvlNow))      // E21 original-front-quest-exp-v1
                : CareerExperienceToNext(lvlNow) * q.Rewards.ExpFactor / 1000;                          // IC-QEXP-1 (before E21)
            if (exp > 0) AddEarnedExperienceToTrack(career, track, exp);
            career.ClientInventory = inv;
            career.Gil = inv.Gil;
            career.RewardedQuestIds.Add(questId);
        }
        else notes.Add("already paid (Career.RewardedQuestIds): no reward");
        if (!paid) RecordArtisanEnrollment(career, q);
        if (qualification == null && OriginalSoulCrystals && IsOriginalJobQuest(q))
            RecordOriginalJobQuest(career, questId, promotion);
        var slot = log.Active[questId].Slot;
        log.Active.Remove(questId);
        log.Completed.Add(questId);
        if (qualification is not null)
        {
            InspectEntryPayment(career,granted,changed,false);
            CommitOptionalQualification(qualification,career,exp,granted,changed);
            RecordOptionalEntry(operation,qualification);
            InspectEntryPayment(career,granted,changed,true);
        }
        if (!paid) EarnQuestAchievements(career, questId);
        var reward = new QuestRewardOutcome(exp, paid ? 0 : q.Rewards.Gil, granted, changed.Values.ToList(), career.Gil, notes);
        if (!paid && earnedMount != null && TravelOf(career).Mounts.Add(earnedMount.Id))
            reward = reward with { Mount = new(earnedMount.Id, earnedMount.Order) };
        return new QuestOutcome("complete", questId, true, null, null, true, true, reward, [], slot);
    });

    /// <summary>E19: a quest whose only step is the class-guild dialogue (data/original-client/quests/playable.json capability "guild-join", e.g. 65719).</summary>
    private static bool IsGuildJoin(QuestDef q) => q.Steps.Count == 1 && q.Steps[0].Type == "guild-join-dialogue";

    /// <summary>
    /// E19 guild join (IC-Q-GUILD-1, implementation_choice): the quest is never active; the join answer of its dialogue completes it at once, without
    /// reward (the sheet lists none: gil 0, ExpFactor 0, no items). Checks: the NPC is the issuer and the accept conditions hold (level, previous quests,
    /// category; the quest-log-full check does not apply, no slot is used). E21: the class of Quest.ClassJobUnlock is unlocked; the
    /// current class is not changed (equipping the class weapon does that). Answer: completeFlag true, cleared false, no entry (the front sends 419 only).
    /// </summary>
    private QuestOutcome GuildJoin(Career career, QuestRules rules, QuestDef q, int npc)
    {
        if (hwProjected && q.ClassJobUnlock is 31 or 32 or 33) return Refuse("complete", q.Id, "hw-qualification-required");
        var log = LogOf(career);
        if (q.IssuerNpc != npc) return Refuse("complete", q.Id, "wrong-npc");
        var why = rules.AcceptBlock(log, q, career.SelectedJobId, Level(career, career.SelectedJobId), OriginalClassJobId(career));
        if (why is not null and not "quest-log-full") return Refuse("complete", q.Id, why);
        log.Active.Remove(q.Id);
        log.Completed.Add(q.Id);
        EarnQuestAchievements(career, q.Id);
        // E21 (original-front-guild-unlock-v1): joining admits the class of Quest.ClassJobUnlock (client-sheet). The class becomes usable
        // (UnlockedJobs + its progression track); the current class is not changed here: equipping that class's weapon does it (WeaponClassChangeTarget).
        var abbr = QuestCatalog.ClassJobIds.FirstOrDefault(kv => kv.Value == q.ClassJobUnlock).Key;
        if (q.ClassJobUnlock > 0 && abbr is not null && catalog.Jobs.Any(j => j.Id == abbr))
        {
            career.UnlockedJobs.Add(abbr);
            career.Progress.TryAdd(catalog.ProgressionTrack(abbr), new JobProgress());
        }
        return new QuestOutcome("complete", q.Id, true, null, null, false, true, null, [], -1);
    }

    /// <summary>One defeat of BNpcName <paramref name="bnpcNameId"/>. killKey (the front's unique key of the defeat) makes it idempotent through the operation id.</summary>
    public List<QuestEntry> QuestKill(Operation operation, int bnpcNameId) => store.Mutate(operation, new { kind = "quest-kill", operation.CharacterId, bnpcNameId }, state =>
        AmbientFieldKill(LogOf(Own(state, operation)), bnpcNameId));

    /// <summary>Test aid (implementation_choice): mark quests completed without rewards, so a later quest of a chain can be tried. Never called by the front on its own.</summary>
    public QuestSnapshot QuestGrant(Operation operation, IReadOnlyList<int> questIds) => store.Mutate(operation, new { kind = "quest-grant", operation.CharacterId, questIds }, state =>
    {
        var career = Own(state, operation);
        var log = LogOf(career);
        if (questIds.Contains(66897) && (questRules?.Catalog.Find(66897) is {OfflineLeviathan:false,BatchRoute:false} ||
            log.Active.GetValueOrDefault(66897)?.LeviathanRoute==true)) return Snap(career);
        if (hwRoutes!=null && questIds.Any(HwJobRoutes.Protected)) return Snap(career);
        if (questIds.Contains(66726) && (questRules?.Catalog.Find(66726) is {OfflineMoogle:false} ||
            log.Active.GetValueOrDefault(66726)?.MoogleRoute==true)) return Snap(career);
        foreach (var id in questIds) { log.Completed.Add(id); log.Active.Remove(id); }
        return Snap(career);
    });

    public AttuneOutcome AetheryteAttune(Operation operation, int id) => store.Mutate(operation, new { kind = "aetheryte-attune", operation.CharacterId, id }, state =>
    {
        var career = Own(state, operation);
        if (id <= 0 || id > 0xFFFF) return new AttuneOutcome(false, "bad-aetheryte", false, id);
        return new AttuneOutcome(true, null, LogOf(career).Attuned.Add(id), id);
    });

    // ------------------------------------------------------------------------------------------------ shops
    public ShopOutcome ShopBuy(Operation operation, int shopId, int index, int qty) =>
        ShopBuy(operation, shopId, index, qty, null);

    // Keep the original receipt payload for index-only callers. When the front
    // supplies the displayed item, a stale index must never charge for another row.
    public ShopOutcome ShopBuy(Operation operation, int shopId, int index, int qty, int? expectedItem) => store.Mutate(operation,
        expectedItem is null ? (object)new { kind = "shop-buy", operation.CharacterId, shopId, index, qty }
                             : new { kind = "shop-buy", operation.CharacterId, shopId, index, qty, expectedItem }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        ShopOutcome No(string r, int item = 0, long total = 0) => new("buy", false, r, shopId, item, qty, total, [], career.Gil, []);
        if (shopCatalog is null) return No("shops-unavailable");
        if (shopCatalog.Find(shopId) is not { } shop) return No("unknown-shop");
        if (index < 0 || index >= shop.Items.Count) return No("bad-index");
        var line = shop.Items[index];
        if (expectedItem is int shown && (shown <= 0 || shown != line.Item)) return No("item-mismatch");
        if (line.Price < 0) return No("unresolved-price", line.Item);   // 39 GilShopItem lines have no resolved price (shops.json "unresolved")
        var itemRules = ItemRules();
        var notes = new List<string>();
        if (itemRules.Items.Find(line.Item) is not { } row) return No("unknown-item", line.Item);
        if (qty < 1 || qty > row.Stack) return No("bad-quantity", line.Item);
        var total = (long)line.Price * qty;
        var inv = InventoryOf(career, itemRules, notes).Clone();
        var g = itemRules.ChangeGil(inv, -total);
        if (!g.Accepted) return No(g.Reason ?? "refused", line.Item, total);
        var a = itemRules.Add(inv, line.Item, qty);
        if (!a.Accepted) return No(a.Reason ?? "refused", line.Item, total);
        career.ClientInventory = inv; career.Gil = inv.Gil;
        if (shop.QuestGate is { } gate) notes.Add($"shop has questGate {gate}: not enforced (IC-SHOP-GATE-1)");
        return new ShopOutcome("buy", true, null, shopId, line.Item, qty, total, a.Changed.Concat(g.Changed).GroupBy(c => (c.Container, c.Slot)).Select(x => x.Last()).ToList(), career.Gil, notes);
    });

    /// <summary>
    /// Sell the item in (container, slot). E19 (MEASURED play-1796683808: the gil-shop window returns [2, container, slot] on EventReturn 486, e.g.
    /// [2, 0, 1] = bag 0 slot 1 and [2, 3500, 17] = armoury main hand slot 17): the window sends no quantity, so the whole stack is sold (INFERRED,
    /// IC-SHOP-SELL-1). Containers: bags 0-3 and the armoury (3200-3209, 3300, 3400, 3500); never the equipped set 1000, gil or crystals.
    /// Price per unit is items.json "sell" (client-sheet, Item.PriceLow); items without one cannot be sold. qty in the outcome = units sold.
    /// </summary>
    public ShopOutcome ShopSell(Operation operation, int shopId, int container, int slot) => MutateBuyback(operation, new { kind = "shop-sell", operation.CharacterId, shopId, container, slot }, (state, list) =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        ShopOutcome No(string r, int item = 0, long total = 0, int qty = 0) => new("sell", false, r, shopId, item, qty, total, [], career.Gil, []);
        if (shopCatalog is null) return No("shops-unavailable");
        if (shopCatalog.Find(shopId) is null) return No("unknown-shop");
        if (!(InvContainers.IsBag(container) || InvContainers.IsArmoury(container))) return No("bad-container");
        if (slot < 0 || slot >= InvContainers.Capacity(container)) return No("bad-slot");
        var itemRules = ItemRules();
        var notes = new List<string>();
        var inv = InventoryOf(career, itemRules, notes).Clone();
        var (c, s) = (container, slot);
        if (inv.Get(c, s) is not { } st) return No("empty-slot");
        var qty = st.Quantity;
        if (qty < 1) return No("bad-quantity", st.ItemId);
        if (itemRules.Items.Find(st.ItemId) is { Untradable: true }) return No("untradable", st.ItemId, 0, qty);
        if (shopCatalog.SellPrice(st.ItemId) is not { } unit || unit <= 0) return No("no-sell-price", st.ItemId, 0, qty);
        var total = (long)unit * qty;
        var itemId = st.ItemId;
        inv.Set(c, s, null);
        var g = itemRules.ChangeGil(inv, total);
        if (!g.Accepted) return No(g.Reason ?? "refused", itemId, total);
        career.ClientInventory = inv; career.Gil = inv.Gil;
        var ch = new List<SlotChange> { new(c, s, inv.Get(c, s)?.ItemId ?? 0, inv.Get(c, s)?.Quantity ?? 0, inv.Get(c, s)?.Hq ?? false, inv.Get(c, s)?.Condition ?? 0, true) };
        ch.AddRange(g.Changed);
        // E20 owner item 4 (implementation_choice, rule original-front-buyback-v1): the last 10 sold stacks of this session (not saved;
        // the original keeps the list until logout / area change), one list for every gil shop, newest first, bought back at the sell price
        list.Insert(0, new BuybackLine(shopId, itemId, qty, unit, st.Hq, st.Condition) { Look = st.Look });
        if (list.Count > BuybackSize) list.RemoveRange(BuybackSize, list.Count - BuybackSize);
        return new ShopOutcome("sell", true, null, shopId, itemId, qty, total, ch, career.Gil, notes);
    });

    public const int BuybackSize = 10;
    private readonly Dictionary<string, List<BuybackLine>> buyback = new(StringComparer.Ordinal);
    // Session rows are not part of SaveState. Stage them under the same operation as the
    // inventory change and publish only after Mutate succeeds. Receipt replay skips update.
    private ShopOutcome MutateBuyback(Operation operation, object payload, Func<SaveState, List<BuybackLine>, ShopOutcome> update)
    {
        List<BuybackLine>? staged = null;
        bool held = false;
        try
        {
            var result = store.Mutate(operation, payload, state =>
            {
                // Keep the store -> session lock order. Mutate invokes this synchronously.
                // Hold through publication so a zone clear cannot resurrect old rows.
                Monitor.Enter(buyback, ref held);
                staged = buyback.TryGetValue(operation.CharacterId, out var rows) ? new(rows) : [];
                return update(state, staged);
            });
            if (staged is not null && result.Accepted)
            {
                if (staged.Count == 0) buyback.Remove(operation.CharacterId);
                else buyback[operation.CharacterId] = staged;
            }
            return result;
        }
        finally
        {
            if (held) Monitor.Exit(buyback);
        }
    }

    public IReadOnlyList<BuybackLine> Buyback(string characterId)
    {
        lock (buyback) return buyback.TryGetValue(characterId, out var rows) ? rows.ToArray() : [];
    }
    /// <summary>E20: the session buy-back list ends with the area (zone change) or logout, as in the original.</summary>
    public void ClearBuyback(string characterId) { lock (buyback) buyback.Remove(characterId); }

    /// <summary>E20 owner item 4: buy back line <paramref name="index"/> (client window [3, index], REFERENCE Kawari) at qty x the price it sold for.</summary>
    public ShopOutcome ShopBuyback(Operation operation, int shopId, int index) => ShopBuyback(operation, shopId, index, validateShop: false);

    public ShopOutcome ShopBuyback(Operation operation, int shopId, int index, bool validateShop) => MutateBuyback(operation, new { kind = validateShop ? "shop-buyback-validated" : "shop-buyback", operation.CharacterId, shopId, index }, (state, list) =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        ShopOutcome No(string r, int item = 0, long total = 0, int qty = 0) => new("buyback", false, r, shopId, item, qty, total, [], career.Gil, []);
        if (validateShop)
        {
            if (shopCatalog is null) return No("shops-unavailable");
            if (shopCatalog.Find(shopId) is null) return No("unknown-shop");
        }
        if (index < 0 || index >= list.Count) return No("bad-index");
        var line = list[index];
        var itemRules = ItemRules();
        var notes = new List<string>();
        var total = line.UnitPrice * line.Qty;
        var inv = InventoryOf(career, itemRules, notes).Clone();
        var g = itemRules.ChangeGil(inv, -total);
        if (!g.Accepted) return No(g.Reason ?? "refused", line.Item, total, line.Qty);
        var a = itemRules.Add(inv, line.Item, line.Qty, line.Hq);
        if (!a.Accepted) return No(a.Reason ?? "refused", line.Item, total, line.Qty);
        if (line.Look is not null || line.Condition != 30000 && itemRules.Items.Find(line.Item) is { IsEquipment: true })
        {
            // A repurchase restores the same piece. Never attach its appearance to an existing stack.
            if (line.Qty != 1 || a.Changed.Count != 1 ||
                itemRules.Items.Find(line.Item) is not { IsEquipment: true, Stack: 1 } ||
                inv.Get(a.Changed[0].Container, a.Changed[0].Slot) is not { Quantity: 1 } restored ||
                restored.ItemId != line.Item || restored.Hq != line.Hq)
                return No("buyback-equipment-mismatch", line.Item, total, line.Qty);
            restored.Look = line.Look;
            restored.Condition = line.Condition;
            a.Changed[0] = a.Changed[0] with { Look = line.Look, Condition = line.Condition };
        }
        career.ClientInventory = inv; career.Gil = inv.Gil;
        list.RemoveAt(index);
        return new ShopOutcome("buyback", true, null, shopId, line.Item, line.Qty, total,
            a.Changed.Concat(g.Changed).GroupBy(c => (c.Container, c.Slot)).Select(x => x.Last()).ToList(), career.Gil, notes);
    });
}
