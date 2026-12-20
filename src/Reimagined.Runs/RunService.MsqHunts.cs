namespace Reimagined.Runs;

public sealed partial class RunService
{
    // Two enemies may have identical names and bases. The reviewed layout row,
    // never that display name, distinguishes individual journal credits.
    private static bool HasCredit(QuestProgress p, MsqBatchSite s) =>
        p.Credited?.Contains(QuestRules.BatchKey(s)) == true;

    private static bool ActiveGroup(MsqBatchStage stage, QuestProgress p, MsqBatchSite enemy) =>
        stage.Triggers == null || stage.Triggers.Any(t=>t.Instance==enemy.Enemy!.Range && HasCredit(p,t));

    private static int ClearedGroups(MsqBatchStage stage, QuestProgress p) =>
        stage.Triggers?.Count(t=>stage.Sites.All(s=>s.Enemy!.Range!=t.Instance || HasCredit(p,s))) ?? 0;

    // Persist the original placement identities, not a client-provided count. Recheck
    // the relation after a reconnect, including authorization and earlier waves.
    private static bool ValidHunt(MsqBatchStage stage, QuestProgress p)
    {
        var sites=stage.Sites;
        if (p.Credited is {Count:>0} credited && !credited.IsSubsetOf(
                sites.Concat(stage.Triggers ?? []).Select(QuestRules.BatchKey))) return false;
        foreach (var (key,value) in p.Counters)
        {
            if (key==stage.HuntGroupCounter)
            {
                if (value!=ClearedGroups(stage,p)) return false;
            }
            else if (key.Length==0 || !sites.Any(s=>s.Enemy!.Counter==key) ||
                     value!=sites.Count(s=>s.Enemy!.Counter==key && HasCredit(p,s))) return false;
        }
        if (stage.HuntGroupCounter is {} meter && p.Counters.GetValueOrDefault(meter)!=ClearedGroups(stage,p))
            return false;
        foreach (var site in sites)
        {
            var e=site.Enemy!;
            if (HasCredit(p,site) && (!ActiveGroup(stage,p,site) ||
                e.Counter.Length>0 && !p.Counters.ContainsKey(e.Counter) ||
                sites.Any(s=>s.Enemy!.Range==e.Range && s.Enemy.Wave<e.Wave && !HasCredit(p,s)))) return false;
        }
        return true;
    }

    private static IEnumerable<MsqBatchSite> PendingHunts(QuestDef def, QuestProgress p)
    {
        if (def.Step(p.Seq)?.BatchHunt is not {} stage || !ValidHunt(stage,p)) yield break;
        // Both proximity and object groups can be visited in any order.
        foreach (var site in stage.Sites)
            if (!HasCredit(p,site) && ActiveGroup(stage,p,site) && !stage.Sites.Any(s=>
                s.Enemy!.Range==site.Enemy!.Range && s.Enemy.Wave<site.Enemy.Wave && !HasCredit(p,s)))
                yield return site;
    }

    private void AddBatchHunts(Career career, List<StoryQuestSpawn> result)
    {
        if (!MsqBatchCatalog.Enabled) return;
        var catalog=QRules().Catalog;
        foreach (var (id,p) in LogOf(career).Active)
        {
            if (p.BatchVersion!=1 || catalog.Find(id) is not {BatchRoute:true} def ||
                def.Step(p.Seq)?.BatchHunt==null || BatchProgressBlock(career,def,p.Seq)!=null) continue;
            foreach (var site in PendingHunts(def,p))
            {
                var e=site.Enemy!;
                var at=site.Position;
                result.Add(new StoryQuestSpawn(id,p.Seq,site.Instance,e.NameId,e.Name,site.Actor,def.Level,
                    site.Territory,at.X,at.Y,at.Z,e.Yaw,null,"msq-field")
                    { TriggerPosition=new(e.Center.X,e.Center.Y,e.Center.Z),TriggerRadius=e.Radius });
            }
        }
    }

    // Only FieldWorlds can redeem a one-use proof from the live monster pool.
    internal QuestOutcome BatchDefeat(Operation op, int id, int seq, int zone, int row,
        int basis, int name, int level, string receipt) =>
        store.Mutate(op,new {kind="msq-field-defeat",op.CharacterId,id,seq,zone,row,basis,name,level,receipt},state =>
    {
        var career=Own(state,op);
        RequireOutsideRunOrField(state,career);
        if (!Guid.TryParseExact(receipt,"N",out _) || QRules().Catalog.Find(id) is not {BatchRoute:true} def ||
            def.Level!=level || BatchProgressBlock(career,def,seq)!=null)
            return Refuse("kill",id,"batch-stage-invalid");
        var p=LogOf(career).Active[id];
        var target=PendingHunts(def,p).SingleOrDefault(s=>s.Instance==row && s.Actor==basis &&
            s.Territory==zone && s.Enemy!.NameId==name);
        if (target==null || !(p.Credited??=[]).Add(QuestRules.BatchKey(target)))
            return Refuse("kill",id,"batch-wrong-target");
        var meter=target.Enemy!.Counter;
        if (meter.Length>0) p.Counters[meter]=p.Counters.GetValueOrDefault(meter)+1;
        var stage=def.Step(seq)!.BatchHunt!;
        if (stage.HuntGroupCounter is {} counter && ClearedGroups(stage,p) is >0 and var cleared)
            p.Counters[counter]=cleared;
        // A trigger is not a defeat. Only the complete set of actual enemy rows advances the quest.
        if (stage.Sites.All(s=>HasCredit(p,s))) QuestRules.Advance(def,p);
        return new QuestOutcome("kill",id,true,null,JournalView(id,p),false,false,null,[],p.Slot);
    });
}
