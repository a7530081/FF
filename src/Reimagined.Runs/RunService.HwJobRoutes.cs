using static Reimagined.Runs.StationObjectives;

namespace Reimagined.Runs;

public sealed record HwJobWindow(string Job,int Level,string Acceptance,Stage Context,int Count,int Seen);

public sealed partial class RunService
{
    private HwJobRoutes? hwRoutes;

    public void AttachHwJobRoutes(HwJobRoutes routes, Func<Operation,int,StationReceipt?> receipts)
    {
        if (!hwProjected || !HwJobRoutes.Enabled || !ReferenceEquals(routes.Skills,catalog) ||
            !ReferenceEquals(routes.Catalog,QRules().Catalog)) throw Error("hw-route-catalog");
        AttachStationReceipts(receipts,true);
        hwRoutes = routes;
    }

    // A display-only aid. No extra nibble names enter the saved QuestWork counters.
    internal static int HwSeen(QuestProgress p) =>
        ((p.Counters.GetValueOrDefault("UI8FH") & 8) >> 3) |
        ((p.Counters.GetValueOrDefault("UI8FH") & 4) >> 1) |
        ((p.Counters.GetValueOrDefault("UI8FH") & 2) << 1);

    // The six bytes are projected in the same high-bit order as the prior
    // multi-talk audit. The ordered server evidence remains authoritative.
    private static int HwFlags(int seen) => ((seen&1)<<3) | ((seen&2)<<1) | ((seen&4)>>1);
    private static int CountSeen(int seen) => System.Numerics.BitOperations.PopCount((uint)seen);

    private static bool ReplayHwContacts(HwJobRoute route, QuestProgress p, out Stage start, out int seen)
    {
        start=default;
        seen=0;
        if (p.Station is not {History:[var offer,var accepted]} journal || string.IsNullOrEmpty(journal.Acceptance) ||
            p.HwContacts is not { } contacts || route.Lead) return false;
        var issuer=route.Steps[0].Sites.Single();
        start=offer.Context;
        if (start.Owner<=0 || start.Attempt<=0 || start.Quest!=route.Definition.Id || start.Sequence!=0 ||
            start.Zone!=issuer.Territory || offer!=new Proof(start,1,true,ActionKind.SceneFinished,0,issuer.Actor,issuer.Instance) ||
            accepted!=offer with {Ordinal=2,Slot=1}) return false;
        int next=1;
        for(int index=0; index<contacts.Length; index++)
        {
            if (next>=route.Steps.Count-1) return false;
            var step=route.Steps[next];
            var proof=contacts[index];
            var slot=-1;
            for (int j=0; j<step.Sites.Count; j++) if (step.Sites[j].Actor==proof.Target) slot=j;
            if (slot<0 || (seen & (1<<slot))!=0) return false;
            var site=step.Sites[slot];
            if (proof!=new Proof(start with {Sequence=step.Seq, Zone=site.Territory},index+1,true,
                ActionKind.SceneFinished,site.Scenes[^1],site.Actor,site.Instance)) return false;
            seen |= 1<<slot;
            if (CountSeen(seen)==step.Sites.Count) { seen=0; next++; }
        }
        return route.Steps[next].Seq==p.Seq && p.Counters.Count==(seen==0 ? 0 : 2) &&
            p.Counters.GetValueOrDefault("UI8AL")==CountSeen(seen) && p.Counters.GetValueOrDefault("UI8FH")==HwFlags(seen);
    }

    private HwJobWindow? HwWindow(Career actor,int quest,int seq,int npc)
    {
        if (!HwJobRoutes.Enabled || hwRoutes==null || !hwRoutes.Routes.TryGetValue(quest,out var route) ||
            !ReferenceEquals(QRules().Catalog.Find(quest),route.Definition) || !OriginalSoulCrystals ||
            !OriginalKitRuns || QuestLockInterim || !mirrorRules || IsCompanion(actor) || stationRead==null ||
            actor.ClientQuests is not { } log || actor.ClientInventory is not { } inv ||
            !EntryPaid(actor,65964) || !route.Definition.Previous.All(id=>EntryPaid(actor,id)) ||
            log.Completed.Contains(quest) || actor.RewardedQuestIds.Contains(quest) ||
            actor.PendingRewardChoices.Contains(quest) || actor.QualifiedJobs.Contains(route.Job) ||
            actor.UnlockedJobs.Contains(route.Job) || actor.Progress.ContainsKey(route.Job) ||
            actor.JobQuests.ContainsKey(quest) || actor.UnlockFlags.Contains($"jobquest.{quest}")) return null;
        var job=actor.SelectedJobId;
        int id=QuestCatalog.ClassJobIds.GetValueOrDefault(job);
        if (id<=0 || !actor.UnlockedJobs.Contains(job) || !catalog.Jobs.Any(j=>j.Id==job && j.SourceClassJobId==id) ||
            !ItemRules().Items.CategoryAllows(142,job) || !QuestRules.ClassAllows(route.Definition,job,OriginalClassJobId(actor)))
            return null;
        var level=Level(actor,job);
        if (level is <50 or >100) return null;
        var worn=inv.Get(InvContainers.Equipped,13);
        if (PromotionForJob(job) is { } parent
            ? !actor.QualifiedJobs.Contains(job) || !EntryPaid(actor,parent.QuestId) || !SoulRequirements(actor,parent) ||
              worn?.ItemId!=parent.SoulCrystalItemId
            : worn!=null || EntryJob(job)) return null;
        if (route.Steps.SingleOrDefault(s=>s.Seq==seq) is not {} step) return null;
        var index=-1;
        for (int i=0;i<step.Sites.Count;i++) if (step.Sites[i].Actor==npc) index=i;
        if (index<0) return null;
        var site=step.Sites[index];
        if (seq==0)
        {
            var reason=QRules().AcceptBlock(log,route.Definition,job,level,OriginalClassJobId(actor));
            if (reason!=null && !(route.Lead && reason=="quest-log-full")) return null;
            return new(job,level,"",new(0,0,quest,0,site.Territory),0,0);
        }
        if (route.Lead || !log.Active.TryGetValue(quest,out var p) || p.AcceptJob!=id || p.Seq!=seq ||
            !ReplayHwContacts(route,p,out var start,out var seen) || (seen & (1<<index))!=0) return null;
        return new(job,level,p.Station!.Acceptance,start with { Sequence=seq,Zone=site.Territory },p.HwContacts!.Length,seen);
    }

    public HwJobWindow? PreviewHwJob(Operation op,int quest,int seq,int npc) =>
        store.Read(state=>HwWindow(Own(state,op),quest,seq,npc));

    private bool HwProof(Operation op,Career c,QuestDef q,int seq,int npc,out StationReceipt? receipt)
    {
        receipt=null;
        if (!q.HwJobRoute || HwWindow(c,q.Id,seq,npc) is not {} current ||
            stationRead?.Invoke(op,q.Id) is not {} confirmation || confirmation.Owner!=c.OwnerId ||
            confirmation.Character!=c.CharacterId || string.IsNullOrWhiteSpace(confirmation.Acceptance)) return false;
        var route=hwRoutes!.Routes[q.Id];
        var site=route.Steps.Single(s=>s.Seq==seq).Sites.Single(n=>n.Actor==npc);
        var ctx=confirmation.Evidence.Context;
        if (seq==0 ? confirmation.Acceptance!=op.Id || ctx.Owner<=0 || ctx.Attempt<=0 ||
            ctx.Quest!=q.Id || ctx.Sequence!=0 || ctx.Zone!=site.Territory :
            confirmation.Acceptance!=current.Acceptance || op.Id==current.Acceptance || ctx!=current.Context) return false;
        int ordinal=seq==0 ? route.Lead?1:2 : seq==255 ? 3 : current.Count+1;
        if (confirmation.Evidence!=new Proof(ctx,ordinal,true,ActionKind.SceneFinished,
            site.Scenes[^1],npc,site.Instance)) return false;
        receipt=confirmation;
        return true;
    }

    public QuestOutcome ApplyHwJob(Operation op,int quest,int seq,int npc)
    {
        if (hwRoutes==null || !hwRoutes.Routes.TryGetValue(quest,out var route) ||
            route.Steps.SingleOrDefault(s=>s.Seq==seq) is not {} step)
            return Refuse("hw-job",quest,"hw-job-unregistered");
        if (seq==255) return QuestComplete(op,quest,npc,-1);
        return store.Mutate(op,new {kind="hw-job",op.CharacterId,quest,seq,npc},state=>
        {
            var c=Own(state,op);
            RequireOutsideRunOrField(state,c);
            var q=route.Definition;
            if (!HwProof(op,c,q,seq,npc,out var proof) || proof==null)
                return Refuse(step.Op,quest,"hw-proof-required");
            if (route.Lead)
            {
                // Single YesNo scene, no journal slot, no item or EXP grant. Bind the
                // zero-value payment in this same transaction for EntryPaid.
                var answer=GuildJoin(c,QRules(),q,npc);
                if (answer.Accepted && !c.RewardedQuestIds.Add(q.Id)) throw Error("hw-duplicate-lead");
                return answer;
            }
            var log=LogOf(c);
            if (seq==0)
            {
                var (p,_)=QRules().Accept(log,q,QuestCatalog.ClassJobIds[c.SelectedJobId]);
                p.Counters.Clear();
                // The host checked both the offer and acceptance scenes in order.
                p.Station=new StationJournal(op.Id,[proof.Evidence with {Ordinal=1,Slot=0},proof.Evidence]);
                p.HwContacts=[];
                return new QuestOutcome("accept",quest,true,null,QuestRules.View(quest,p),false,false,null,[],p.Slot);
            }
            var progress=log.Active[quest];
            int seen=HwSeen(progress);
            int slot=Enumerable.Range(0,step.Sites.Count).Single(i=>step.Sites[i].Actor==npc);
            seen|=1<<slot;
            progress.HwContacts=[..progress.HwContacts!,proof.Evidence];
            progress.Counters.Clear();
            if (CountSeen(seen)==step.Sites.Count)
                progress.Seq=q.NextSeq(seq)??throw Error("hw-route-order");
            else
            {
                progress.Counters["UI8AL"]=CountSeen(seen);
                progress.Counters["UI8FH"]=HwFlags(seen);
            }
            if (!ReplayHwContacts(route,progress,out _,out _)) throw Error("hw-route-replay");
            return new QuestOutcome("talk",quest,true,null,QuestRules.View(quest,progress),false,false,null,[],progress.Slot);
        });
    }
}
