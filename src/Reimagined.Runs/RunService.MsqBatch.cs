using System.Text.Json;

namespace Reimagined.Runs;

// A single bridge dispatch may undo its exact, still-current advance if the
// host refuses the subsequent relocation. No ticket is serialized or exposed.
public sealed class MsqStepCheckpoint
{
    internal sealed record State(string Owner, string Character, MsqBatchCatalog Catalog,
        int Quest, byte[]? Before, byte[] After);
    private State? captured;
    public bool Captured => captured != null;
    internal void Capture(Operation operation, MsqBatchCatalog catalog, int id, byte[]? before, QuestProgress after)
    {
        if (Interlocked.CompareExchange(ref captured, new State(operation.OwnerId,operation.CharacterId,
                catalog,id,before,Snapshot(after)), null) != null)
            throw new InvalidOperationException("Batch move checkpoint already active");
    }
    internal State? Take() => Interlocked.Exchange(ref captured,null);
    internal static byte[] Snapshot(QuestProgress state) => JsonSerializer.SerializeToUtf8Bytes(state,Json.Options);
}

// This short-lived handle is owned by a single connected bridge. Never persist a
// timer or accept a duration, a job or the start time from the wire.
public sealed class MsqWaitTicket
{
    private readonly long started = System.Diagnostics.Stopwatch.GetTimestamp();
    private readonly string owner, character, job;
    private readonly int id, seq;
    private readonly MsqBatchSite site;
    private readonly MsqBatchCatalog catalog;
    private int spent;
    public string Nonce { get; } = Guid.NewGuid().ToString("N");

    // TC EventAction.CastTime, allow only rows used by a verified interaction.
    public static int DurationSeconds(int eventAction) => eventAction switch
    {
        20 or 23 => 1, 1 or 2 or 11 or 21 or 26 or 30 or 31 or 53 or 68 => 2, 3 or 7 or 12 or 22 or 35 or 50 or 54 or 56 or 60 or 72 or 100 => 5, 13 or 41 or 55 => 10, _ => 0
    };

    internal MsqWaitTicket(Operation op, string job, MsqBatchCatalog catalog, int id, int seq, MsqBatchSite site)
    {
        owner = op.OwnerId;
        character = op.CharacterId;
        this.job = job;
        this.catalog = catalog;
        this.id = id;
        this.seq = seq;
        this.site = site;
    }

    internal string? Consume(Operation op, string currentJob, MsqBatchCatalog attached, int quest,
                             int sequence, MsqBatchSite target)
    {
        if (Interlocked.Exchange(ref spent,1) != 0 || owner != op.OwnerId || character != op.CharacterId ||
            job != currentJob || id != quest || seq != sequence || !ReferenceEquals(catalog,attached) ||
            !ReferenceEquals(site,target))
            return "batch-wait-stale";
        var seconds = System.Diagnostics.Stopwatch.GetElapsedTime(started).TotalSeconds;
        var required = DurationSeconds(site.EventAction);
        if (seconds > 600 || required == 0) return "batch-wait-stale";
        return seconds < required ? "batch-wait-early" : null;
    }
}

public sealed partial class QuestRules
{
    // Use the same actor + placement key, persisted credits and nibble counter as other objectives.
    internal static long BatchKey(MsqBatchSite site) => ((long)site.Actor << 32) | (uint)site.Instance;
    internal static (bool Ok, string? Reason, QuestEntry? Entry) CreditBatch(QuestDef q, QuestProgress p,
        MsqBatchStage stage, MsqBatchSite target)
    {
        var count=p.Credited?.Count ?? 0;
        if (!q.BatchRoute || p.BatchVersion!=1 || p.Seq!=stage.Seq || stage.Counter==null ||
            q.Step(p.Seq) is not {} st || st.Qty!=stage.Sites.Count || st.Qty<2 ||
            st.TodoCounter!=(stage.Counter.Length==0 ? null : stage.Counter) ||
            (stage.Counter.Length>0 && p.Counters.GetValueOrDefault(stage.Counter)!=count) ||
            (target.Flag!=null && (QuestVars.Rule8(q,p.Seq)==null || stage.Sites.Any(s =>
                p.Counters.GetValueOrDefault(s.Flag!)!=stage.Sites.Count(t=>t.Flag==s.Flag &&
                    p.Credited?.Contains(BatchKey(t))==true)))) ||
            count>=st.Qty || (p.Credited!=null && !p.Credited.IsSubsetOf(stage.Sites.Select(BatchKey))) ||
            !stage.Sites.Contains(target)) return (false,"batch-invalid-credits",null);
        return Credit(q,p,st,BatchKey(target),st.Qty,countInstances:true);
    }
}

public sealed partial class RunService
{
    // Each distinct recipient consumes the declared units. Derive the balance from
    // the server journal so reconnects cannot replenish an incomplete delivery.
    // Project the client count onto a detached journal entry, never onto the player's bag.
    private QuestEntry JournalView(int id, QuestProgress p, QuestEntry? prepared = null)
    {
        var entry = prepared ?? QuestRules.View(id,p);
        if (p.BatchVersion!=1 || !MsqBatchCatalog.Enabled ||
            questRules?.Catalog.Find(id) is not { BatchRoute:true } def) return entry;
        if (def.BatchDeliveries?.GetValueOrDefault(p.Seq) is {} balance)
        {
            int credited=balance.OnlyInstance==0 ? p.Credited?.Count ?? 0 :
                p.Credited?.Any(k=>(uint)k==(uint)balance.OnlyInstance)==true ? 1 : 0;
            int remaining=balance.AtStart - balance.PerRecipient*credited;
            int field=Array.IndexOf(QuestCatalog.CounterNames,balance.Field);
            if (field<0 || remaining is <0 or >15 || remaining==0 && balance.PerRecipient>=0)
                throw new InvalidDataException("invalid delivery journal");
            int shift=(field&1)*4;
            if (remaining>0) entry.Counters[balance.Field]=remaining;
            entry.Vars[field/2]=(entry.Vars[field/2]&~(15<<shift)) | (remaining<<shift);
        }
        else if (def.BatchPicker is {} use && use.Sites[0].Picker is {} picker &&
            p.Seq>=picker.From && p.Seq<=use.Seq)
        {
            var remaining = use.Sites.Count - (p.Seq==use.Seq ? p.Credited?.Count ?? 0 : 0);
            if (remaining>0 && remaining<=use.Sites.Count)
            {
                int index=picker.Counter=="UI8CH" ? 2 : 1;
                entry.Counters[picker.Counter]=remaining;
                entry.Vars[index]=(entry.Vars[index]&15) | (remaining<<4);
            }
        }
        else if (def.Step(p.Seq)?.Type=="deliver" || def.BatchItemFrom>0 && p.Seq>=def.BatchItemFrom ||
                 def.BatchCarryUntil>0 && p.Seq>0 && p.Seq<=def.BatchCarryUntil)
        {
            int held = def.Step(p.Seq) is { Type:"deliver", Qty:>1 } stage
                ? Math.Clamp(stage.Qty - (p.Credited?.Count ?? 0), 0, stage.Qty) : 1;
            entry.Counters["UI8BH"] = held;
            entry.Vars[1] = (entry.Vars[1] & 15) | (held << 4);
        }
        // Only a catalog-validated probe followed by a separate handover can
        // have both values. Keep the tool in the low nibble, even after pickup.
        if (def.BatchCarryUntil>0 && def.BatchItemFrom>def.BatchCarryUntil && p.Seq>def.BatchCarryUntil)
        {
            entry.Counters["UI8BL"]=1;
            entry.Vars[1]=(entry.Vars[1]&0xf0) | 1;
        }
        return entry;
    }

    private sealed record WaitApproval(string Job, bool Credited);

    public MsqWaitTicket? BeginMsqWait(Operation operation, MsqBatchCatalog catalog, int id, int seq,
                                       int instance, out string refusal)
    {
        refusal = "batch-stage-invalid";
        if (!MsqBatchCatalog.Enabled || !catalog.Routes.TryGetValue(id, out var route) ||
            !ReferenceEquals(catalog.Catalog, QRules().Catalog) ||
            !ReferenceEquals(catalog.Catalog.Find(id), route.Definition) ||
            route.Steps.FirstOrDefault(s => s.Seq == seq) is not { Block:"" } stage ||
            stage.WaitTargets()?.SingleOrDefault(s => s.Instance==instance) is not {} site ||
            MsqWaitTicket.DurationSeconds(site.EventAction)==0)
            return null;
        // The session ticket retains the exact live catalogue and site, never a serialized copy.
        var check = store.Read<WaitApproval?>(state =>
        {
            var career = Own(state,operation);
            RequireOutsideRunOrField(state,career);
            if (BatchProgressBlock(career,route.Definition,seq) != null) return null;
            var p = LogOf(career).Active[id];
            return new WaitApproval(career.SelectedJobId,
                (stage.Counter != null || stage.Op == "kill") && HasCredit(p,site));
        });
        if (check == null) return null;
        if (check.Credited) { refusal = "already-credited"; return null; }
        return new MsqWaitTicket(operation,check.Job,catalog,id,seq,site);
    }

    public bool RestoreMsqMove(Operation operation, MsqBatchCatalog catalog, MsqStepCheckpoint checkpoint)
    {
        var saved = checkpoint.Take();
        if (saved == null || saved.Owner != operation.OwnerId || saved.Character != operation.CharacterId ||
            !ReferenceEquals(catalog,saved.Catalog) || !ReferenceEquals(catalog.Catalog,QRules().Catalog) ||
            !catalog.Routes.TryGetValue(saved.Quest,out var route)) return false;
        // An offer has no prior entry. Only that exact route can remove one on failed travel.
        var before = saved.Before == null ? null : JsonSerializer.Deserialize<QuestProgress>(saved.Before,Json.Options);
        if (saved.Before == null ? route.Steps[0] is not { Seq:0, Op:"accept", Sites:[{Move:not null}] }
            : before is not {BatchVersion:1, Seq:>0} ||
              !route.Steps.Any(s => s.Seq == before.Seq && s.Sites is [{Move:not null}])) return false;
        return store.Mutate(operation,new {kind="batch-move-undo",operation.CharacterId,saved.Quest,Seq=before?.Seq ?? 0}, state =>
        {
            var log = LogOf(Own(state,operation));
            if (log.Completed.Contains(saved.Quest) || !log.Active.TryGetValue(saved.Quest,out var current) ||
                !MsqStepCheckpoint.Snapshot(current).AsSpan().SequenceEqual(saved.After)) return false;
            if (before == null) return log.Active.Remove(saved.Quest);
            log.Active[saved.Quest] = before;
            return true;
        });
    }

    // The bridge has already validated the interaction and the server's current position.
    // Resolve the step from the attached catalogue again, never from a client-supplied target.
    public QuestOutcome ApplyMsqBatch(Operation operation, MsqBatchCatalog catalog, int id, int seq, string action, int choice,
                                      int instance, MsqWaitTicket? ticket = null, int eventItem = 0, int tradeResult = 0,
                                      MsqStepCheckpoint? checkpoint = null)
    {
        if (!MsqBatchCatalog.Enabled || !catalog.Routes.TryGetValue(id, out var route) ||
            !ReferenceEquals(catalog.Catalog, QRules().Catalog) ||
            !ReferenceEquals(catalog.Catalog.Find(id), route.Definition) || !route.Definition.BatchRoute)
            return Refuse(action,id,"batch-unavailable");
        var step = route.Steps.FirstOrDefault(s => s.Seq == seq);
        if (action == "depart")
        {
            // A gate never advances the journal, including a return trip to a report site.
            if (step is not { Block:"", Op:"arrival" or "talk" or "complete", Departure:{ Move:not null } from } ||
                instance != from.Instance || choice != -1 || eventItem != 0 || tradeResult != 0 || ticket != null)
                return Refuse(action,id,"batch-wrong-target");
            return store.Read(state =>
            {
                var career = Own(state,operation);
                RequireOutsideRunOrField(state,career);
                if (BatchProgressBlock(career,route.Definition,seq) is {} error) return Refuse(action,id,error);
                var current = LogOf(career).Active[id];
                return new QuestOutcome(action,id,true,null,JournalView(id,current),false,false,null,[],current.Slot);
            });
        }
        if (step is not { Block:"" } || step.ActionTargets(action) is not {Count:>0} targets)
            return Refuse(action,id,"batch-stage-blocked");
        if (targets.SingleOrDefault(s => s.Instance==instance) is not {} site)
            return Refuse(action,id,"batch-wrong-target");
        if (site.Move != null && action != "complete" && checkpoint is not { Captured:false })
            return Refuse(action,id,"batch-movement-unavailable");
        if (site.EventItem > 0)
        {
            if (eventItem <= 0 || eventItem != site.EventItem) return Refuse(action,id,"batch-wrong-item");
            if (tradeResult != 1) return Refuse(action,id,"batch-handover-required");
        }
        else if (eventItem != 0 || tradeResult != 0) return Refuse(action,id,"batch-invalid-frame");
        var def = route.Definition;
        if (action == "complete" && seq == 255)
            return QuestCompleteCore(operation,id,def.ReceiverNpc,choice,false,batch:route,
                batchWait:site.EventAction>0 ? (catalog,ticket) : null);
        if (choice != -1 || (seq == 0 ? action != "accept" : action is not ("talk" or "interact" or "wait" or "arrival" or "deliver" or "say" or "probe" or "remount")))
            return Refuse(action,id,"batch-stage-invalid");
        return store.Mutate(operation, new { kind = "batch-step", operation.CharacterId, id, seq, action, instance }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            var log = LogOf(career);
            if (action == "accept")
            {
                var snapshot = Snap(career);
                if (MsqBatchEligibility.Block(route,snapshot,KnownClears(career),ItemRules().Items) is {} why)
                    return Refuse(action,id,why);
                var (progress, entry) = QRules().Accept(log,def,snapshot.JobId);
                FieldCollection.Supply(id,progress);
                if (site.Move != null) checkpoint!.Capture(operation,catalog,id,null,progress);
                return new QuestOutcome(action,id,true,null,JournalView(id,progress,id==68847?null:entry),false,false,null,[],progress.Slot);
            }
            if (BatchProgressBlock(career,def,seq) is {} block) return Refuse(action,id,block);
            if (site.EventAction > 0)
            {
                if ((step.Counter != null || step.Op == "kill") && HasCredit(log.Active[id],site))
                    return Refuse(action,id,"already-credited");
                if (ticket == null) return Refuse(action,id,"batch-wait-stale");
                if (ticket.Consume(operation,career.SelectedJobId,catalog,id,seq,site) is {} issue)
                    return Refuse(action,id,issue);
            }
            var current = log.Active[id];
            if(action=="deliver" && id is 67150 or 68847 or 70461)
            {
                if(current.WildCredits is not {Count:1} bag || bag.GetValueOrDefault(site.EventItem)!=1 ||
                    current.Counters.GetValueOrDefault("UI8BH")!=1)
                    return Refuse(action,id,"batch-collection-missing");
                current.WildCredits=null;
                current.Counters.Remove("UI8BH");
            }
            if (step.Ride is {} ride)
            {
                bool retry=action=="remount";
                if (ApplyRide(career,current,ride,retry) is {} issue) return Refuse(action,id,issue);
                if (retry) return new QuestOutcome(action,id,true,null,JournalView(id,current),false,false,null,[],current.Slot);
            }
            if (step.Op == "kill")
            {
                if (!ValidHunt(step,current)) return Refuse(action,id,"batch-stage-invalid");
                if (!(current.Credited??=[]).Add(QuestRules.BatchKey(site))) return Refuse(action,id,"already-credited");
                SettleHunt(def,step,current);
                return new QuestOutcome(action,id,true,null,JournalView(id,current),false,false,null,[],current.Slot);
            }
            if (step.Counter != null)
            {
                var result = QuestRules.CreditBatch(def,current,step,site);
                return result.Ok
                    ? new QuestOutcome(action,id,true,null,JournalView(id,current,result.Entry),false,false,null,[],current.Slot)
                    : Refuse(action,id,result.Reason!);
            }
            if (id==65965)
            {
                if (seq!=1 || action!="interact" || site is not {Kind:"eobj",Actor:2005045,Instance:5580959,
                    Territory:156,Scenes:[6,7],Clips:[7],Fade:true,Move:null} || current.OathWitnessed)
                    return Refuse(action,id,"invalid-oath-scene");
                current.OathWitnessed=true;
            }
            var previous = site.Move != null ? MsqStepCheckpoint.Snapshot(current) : null;
            if (id==MsqRide.Lesson && seq==1)
            {
                if (!MsqRide.WaterEnabled || previous==null || current.BatchRideLeg!=0)
                    return Refuse(action,id,"batch-move-unavailable");
                current.BatchRideLeg=-1;
            }
            QuestRules.Advance(def,current);
            FieldCollection.Supply(id,current);
            if (previous != null) checkpoint!.Capture(operation,catalog,id,previous,current);
            return new QuestOutcome(action,id,true,null,JournalView(id,current),false,false,null,[],current.Slot);
        });
    }

    // Deny only affected payments if the current projection could not be loaded.
    // The 34 MSQ sources come from the pinned flight-progress/main.json. Checking
    // membership in zone.Main as well prevents claiming against a stale attachment.
    private bool BatchCurrentUnavailable(int id) => (id is
        67144 or 67153 or 67170 or 67183 or 67196 or 67200 or 67201 or 67202 or 67203 or
        67204 or 68026 or 68035 or 68052 or 68069 or 68082 or 68089 or 68840 or 68856 or
        68876 or 69157 or 69179 or 69189 or 69931 or 69943 or 69952 or 69973 or 69984 or
        69999 or 70424 or 70431 or 70445 or 70461 or 70480 or 70494) &&
        (flightRequirements is not { } data || !data.Values.Any(zone => zone.Main.Contains(id)));

    private string? BatchProgressBlock(Career career, QuestDef q, int seq)
    {
        if (!MsqBatchCatalog.Enabled || !q.BatchRoute) return "batch-disabled";
        var log = LogOf(career);
        if (!log.Active.TryGetValue(q.Id,out var p) || p.BatchVersion != 1 || p.Seq != seq ||
            log.Completed.Contains(q.Id) || !q.Previous.All(log.Completed.Contains)) return "batch-stage-invalid";
        if (SoloFor(q.Id) is {} solo && seq>solo.Prompt.Sequence &&
            (!ChapterSoloEnabled || p.ChapterSolo is not {Won:true,Instance:>0,Token.Length:32} proof ||
             proof.Battle!=solo.Battle)) return "chapter-solo-required";
        if (seq==255 && ExpansionDutySteps.ForQuest(q.Id) is {} route &&
            (route.IsBound(q) || p.ExpansionRegistration!=null) &&
            (!ExpansionDutySteps.Enabled || !route.IsBound(q) || p.PendingDutyReturn!=null ||
             p.ExpansionRegistration is not {Returned:true,Instance:>0,Token.Length:32}))
            return "expansion-return-required";
        if (q.BatchCarryUntil>0 && q.BatchItemFrom>q.BatchCarryUntil &&
            (!MsqRide.WaterEnabled || !log.Completed.Contains(MsqRide.Lesson) ||
             career.ClientTravel is not {Swimming:true,Diving:true,Flying:false,Mounted:0}))
            return "batch-dive-required";
        if (q.Id==MsqRide.Delivery && seq>=4 && p.BatchRideLeg!=3) return "batch-ride-history";
        var job = career.SelectedJobId;
        if (QuestCatalog.ClassJobIds.GetValueOrDefault(job) <= 0 || !ItemRules().Items.CategoryAllows(142,job))
            return "class";
        return Level(career,job) < q.Level ? "level" : null;
    }
}
