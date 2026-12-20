namespace Reimagined.Runs;

public sealed partial class RunService
{
    // Two enemies may have identical names and bases. The reviewed layout row,
    // never that display name, distinguishes individual journal credits.
    private static long HuntKey(MsqBatchSite site) => ((long)site.Actor << 32) | (uint)site.Instance;

    private static IEnumerable<MsqBatchSite> PendingHunts(QuestDef def, QuestProgress p)
    {
        if (def.Step(p.Seq)?.BatchEnemies is not { Count: >0 } sites) yield break;
        bool Done(MsqBatchSite site) => p.Credited?.Contains(HuntKey(site)) == true;
        if (p.Credited != null && !p.Credited.IsSubsetOf(sites.Select(HuntKey))) yield break;
        foreach (var counter in p.Counters)
            if (counter.Key is not ("UI8AL" or "UI8BH") ||
                counter.Value != sites.Count(s => Done(s) && s.Enemy!.Counter == counter.Key)) yield break;
        // Each range has its own waves. Visiting the two sites in the other order is valid.
        foreach (var site in sites)
        {
            var e=site.Enemy!;
            if (Done(site) && (e.Counter.Length>0 && !p.Counters.ContainsKey(e.Counter) ||
                sites.Any(s=>s.Enemy!.Range==e.Range && s.Enemy.Wave<e.Wave && !Done(s)))) yield break;
        }
        foreach (var site in sites)
            if (!Done(site) && !sites.Any(s=>s.Enemy!.Range==site.Enemy!.Range &&
                s.Enemy.Wave<site.Enemy.Wave && !Done(s))) yield return site;
    }

    private void AddBatchHunts(Career career, List<StoryQuestSpawn> result)
    {
        if (!MsqBatchCatalog.Enabled) return;
        var catalog=QRules().Catalog;
        foreach (var (id,p) in LogOf(career).Active)
        {
            if (p.BatchVersion!=1 || catalog.Find(id) is not {BatchRoute:true} def ||
                def.Step(p.Seq)?.BatchEnemies==null || BatchProgressBlock(career,def,p.Seq)!=null) continue;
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
        if (target==null || !(p.Credited??=[]).Add(HuntKey(target)))
            return Refuse("kill",id,"batch-wrong-target");
        var meter=target.Enemy!.Counter;
        if (meter.Length>0) p.Counters[meter]=p.Counters.GetValueOrDefault(meter)+1;
        if (p.Credited.Count==def.Step(seq)!.BatchEnemies!.Count) QuestRules.Advance(def,p);
        return new QuestOutcome("kill",id,true,null,JournalView(id,p),false,false,null,[],p.Slot);
    });
}
