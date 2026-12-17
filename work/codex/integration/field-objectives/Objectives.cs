internal sealed partial class FieldObjectives
{
    private static readonly (int Site,int Bit,long Row,int Basis,int Name)[] Placements=[
        (1,1,5857532,4381,3895),(1,2,5857533,4382,3897),(2,4,5857535,4380,3896),(2,8,5857536,4382,3897)];
    private void Confirm(int seq,int sites,int defeated,int total,int a,int b)
    {
        var now=Current();
        Check(now.Seq==seq && now.PatrolMask==sites && now.Vars.SequenceEqual([a,b,0,0,0,0]),
            $"Expected seq {seq} sites {sites} vars [{a},{b},0,0,0,0], got {JsonSerializer.Serialize(now)}");
        var saved=Career().ClientQuests!.Active[id].FieldProof;
        if (saved!=null || sites!=0 || total!=0)
            Check(saved!=null && saved.Sites==sites && saved.Defeated==defeated &&
                saved.Deaths.Length==total && saved.Deaths.Distinct().Count()==total &&
                saved.Deaths.All(receipt=>Guid.TryParseExact(receipt,"N",out _)),"Wrong or repeated proof");
        Check(!Career().RewardedQuestIds.Contains(id),"Premature reward");
        if (seq!=255)
        {
            var before=Fingerprint();
            Check(!runs.QuestComplete(Op("early"),id,plans[id][^1].Npc,option).Accepted &&
                Fingerprint()==before,"Premature direct settlement");
        }
    }
    private void SupplyCount(int n)
    {
        Confirm(n==3?255:2,0,0,n,0,n*16);
        Check(Current().Counters.GetValueOrDefault("UI8BH")==n && Career().ClientInventory!.Count(2001572)==0 &&
            Pending().Length==0,"Supply counter, false inventory drop or patrol bleed");
    }
    private void TestSupply()
    {
        SupplyCount(0);
        if(Thorough)
        {
            Ordinary(3471,"synthetic");
            Reject("invented field defeat",Message(id,plans[id][2]));
            var target=SupplySite(13);
            Visit(397,target.Home,true);
            Retreat(target.Id);
            var expired=SupplyFight(12);
            Leave();
            DenyCredit("ended visit",expired);
            target=SupplySite(12);
            Visit(397,target.Home,true);
            DenyCredit("previous visit",expired);
            Leave();
            SupplyCount(0);
        }
        for(int turn=0;turn<3;turn++)
        {
            var death=SupplyFight(index*3+turn);
            Credit(death);
            SupplyCount(turn+1);
            Reload();
            SupplyCount(turn+1);
            DenyCredit("old receipt after reload",death);
        }
        if(Thorough)
        {
            var extra=SupplyFight(13);
            DenyCredit("fourth defeat",extra);
            Leave();
            SupplyCount(3);
        }
    }
    private void PatrolCount(int sites,int defeated)
    {
        int one=BitOperations.PopCount((uint)(defeated&3)), two=BitOperations.PopCount((uint)(defeated&12)),
            three=(sites&4)==0?0:1;
        int done=(one==2?1:0)+(two==2?1:0)+three;
        Confirm(done==3?255:2,sites,defeated,one+two,done==3?0:done*16+three,done==3?0:two*16+one);
        var expected=Placements.Where(p=>(p.Site&sites)!=0 && (p.Bit&defeated)==0).ToArray();
        var pending=Pending();
        Check(pending.Length==expected.Length && pending.Zip(expected).All(pair=>
            pair.First is {QuestId:Patrol,TodoIndex:2,Level:50,TerritoryId:401} &&
            pair.First.LayoutInstanceId==pair.Second.Row && pair.First.BNpcBaseId==pair.Second.Basis &&
            pair.First.BNpcNameId==pair.Second.Name),"Wrong pending patrol placements");
        if(fields.Present(Actor))
        {
            Check(fields.QuestMonsters(Actor).Count==pending.Length,"Wrong event actor count");
            foreach(var spawn in pending) _=EventId(spawn);
        }
    }
    private void TestPatrol(int[] order)
    {
        int sites=0, defeated=0;
        PatrolCount(sites,defeated);
        if(Thorough)
        {
            foreach(var row in Placements) Ordinary(row.Name,$"qq67128.2.{row.Row}.1");
            var unrelated=SupplyFight(13);
            DenyCredit("no matching active quest",unrelated);
            Leave();
            PatrolCount(sites,defeated);
        }
        void Pair(int bit)
        {
            while(Pending().FirstOrDefault(s=>Placements.Any(p=>p.Row==s.LayoutInstanceId && p.Site==bit)) is {} target)
            {
                VisitEvent(target);
                var batch=Fight(EventId(target));
                foreach(var death in batch)
                {
                    var row=Placements.Single(p=>p.Row==death.Spawn.InstanceId);
                    Check(row.Site==bit && (row.Bit&defeated)==0 && row.Name==death.Kill.BNpcNameId &&
                          row.Basis==death.Spawn.BNpcBaseId && !FieldWorlds.IsConfirmedSupplyDeath(death),
                          "Wrong patrol pair or duplicate layout");
                    Credit(death);
                    defeated|=row.Bit;
                    PatrolCount(sites,defeated);
                }
                Reload();
                PatrolCount(sites,defeated);
                foreach(var death in batch) DenyCredit("old receipt after patrol reload",death);
            }
        }
        if(Thorough)
        {
            var site=plans[id].Single(s=>s.Eobj==2005409);
            Visit(401,site.Point,false);
            var request=Message(id,site);
            var before=Fingerprint();
            Check(!runs.QuestInteract(Op("generic-interact"),id,site.Eobj,site.Instance).Accepted &&
                  Fingerprint()==before,"Generic object interaction bypass");
            Accept(request);
            PatrolCount(1,0);
            var abandon=new JsonObject {["type"]="quest-op",["ctx"]=(long)++serial,["questId"]=id,["op"]="abandon"};
            Accept(abandon);
            Check(!Snapshot().Active.Any(s=>s.Quest==id) && Pending().Length==0 &&
                  fields.QuestMonsters(Actor).Count==0 && !Snapshot().Completed.Contains(id),
                  "Abandonment retained actors or quest state");
            Reload();
            Play(id,plans[id][0]);
            Play(id,plans[id][1]);
            PatrolCount(0,0);
        }
        foreach(int bit in order)
        {
            var site=plans[id].Single(s=>s.Eobj==2005409+BitOperations.TrailingZeroCount((uint)bit));
            if(Thorough) Guards(site);
            Visit(401,site.Point,false);
            PatrolCount(sites,defeated);
            var request=Message(id,site);
            var reply=Accept(request);
            sites|=bit;
            CheckReply(reply["entry"],"patrol trigger");
            PatrolCount(sites,defeated);
            Reject("duplicate site",request);
            if(Thorough && bit!=4)
            {
                var spawn=Pending().First(s=>Placements.Any(p=>p.Site==bit && p.Row==s.LayoutInstanceId));
                Retreat(EventId(spawn));
                PatrolCount(sites,defeated);
            }
            Reload();
            PatrolCount(sites,defeated);
            Reject("duplicate site after restart",request);
            if(index%2==0 && bit!=4) Pair(bit);
        }
        // Alternate between immediate fights and registering all three sites first.
        // The latter must restore both distinct placements sharing BNpcName 3897.
        if(index%2==1)
        {
            Check(sites==7 && Current().Seq==2 && Pending().Length==4,"Three clicks cannot replace combat");
            foreach(int bit in order.Reverse().Where(b=>b!=4)) Pair(bit);
        }
        Check(sites==7 && defeated==15 && Current().Seq==255 && Current().PatrolMask==7,"Incomplete patrol");
    }
    private void FullBag(JsonObject claim)
    {
        var inv=Career().ClientInventory!;
        int free=InvContainers.Bags.Sum(c=>InvContainers.Capacity(c)) -
            inv.All().Count(x=>InvContainers.IsBag(x.Container));
        var filler=items.Rows.Values.Where(r=>r.Id>19 && r.Id!=5825 && !r.IsEquipment &&
            !r.Indisposable && !r.Unique && r.Stack>0 && r.Stack<=999 && inv.Count(r.Id)==0).MinBy(r=>r.Id)!;
        Check(free>0 && inv.Count(5825)==0 && runs.GrantItem(Op("fill"),filler.Id,free*filler.Stack).Result.Accepted,
              "Could not prepare full-bag case");
        Reject("bag full",claim,"reward-bag-full");
        Reload();
        Reject("bag full after reload",claim,"reward-bag-full");
        var slot=Career().ClientInventory!.All().First(x=>x.Stack.ItemId==filler.Id && InvContainers.IsBag(x.Container));
        var discard=new InventoryRequest("discard",slot.Container,slot.Slot,slot.Stack.Quantity,slot.Stack.ItemId);
        Check(runs.InventoryOperate(Op("make-room"),discard).Result.Accepted,"Could not free slot");
        fullBags++;
    }
    private void Settle()
    {
        Leave();
        var report=plans[id][^1];
        if(Thorough) Guards(report);
        At(report);
        int[] rewards=Options(id);
        int award=rewards[option], count=option==3 ? 5 : 1;
        int choice=index is 1 or 2 ? award : option;
        var claim=Message(id,report,choice);
        var cancelled=claim.DeepClone().AsObject();
        cancelled["cancelled"]=true;
        Reject("cancelled report",cancelled);
        if (id==Supply)
        {
            string before=Fingerprint();
            Check(!runs.QuestComplete(Op("without-receipt"),id,report.Npc,choice).Accepted &&
                Fingerprint()==before,"Direct settlement without required hand-in");
        }
        if(option==3) FullBag(claim);
        var old=Career();
        int Count(Career c,int item,bool high)=>c.ClientInventory!.All()
            .Where(e=>e.Stack.ItemId==item && e.Stack.Hq==high).Sum(e=>e.Stack.Quantity);
        long LifetimeXp(Career c)
        {
            var p=c.Progress[jobs.ProgressionTrack("THM")];
            return p.Experience+Enumerable.Range(1,p.Level-1).Sum(RunService.CareerExperienceToNext);
        }
        long xp=book.QuestExp!.Career(400,50,50,RunService.CareerExperienceToNext(50));
        long gil=id==Supply?545:658;
        string other=Fingerprint(Peer);
        payment=null;
        var answer=Accept(claim);
        var fresh=Career();
        Check((bool?)answer["completeFlag"]==true && Snapshot().Completed.Contains(id) &&
            fresh.RewardedQuestIds.Contains(id) && !fresh.ClientQuests!.Active.ContainsKey(id) &&
            Fingerprint(Peer)==other,"Missing completion or changed peer");
        var reward=answer["reward"]!.AsObject();
        Check((long)reward["exp"]! ==xp && LifetimeXp(fresh)-LifetimeXp(old)==xp &&
              (long)reward["gil"]! ==gil && fresh.Gil-old.Gil==gil,"Reported or applied reward mismatch");
        var listed=reward["items"]!.AsArray();
        Check(listed.Count==1 && (int)listed[0]!["item"]! ==award && (int)listed[0]!["qty"]! ==count,
              "Incorrect displayed award");
        foreach(int item in rewards)
            foreach(bool high in new[]{false,true})
                Check(Count(fresh,item,high)-Count(old,item,high)==(item==award && high==(option!=3) ? count : 0),
                      "Unexpected inventory delta "+item+" "+high);
        payouts++;
        var key=payment??throw new InvalidDataException("No settlement operation");
        void Replayed()
        {
            long revision=runs.Revision;
            string before=Fingerprint();
            QuestOutcome Again(int selected)=>id==Supply
                ? runs.ExpansionSupplyReport(key,report.Npc,selected,new QuestRules.EventItemReceipt(255,2001572,3))
                : runs.QuestComplete(key,id,report.Npc,selected);
            var repeat=Again(choice);
            Check(repeat.Accepted && repeat.CompleteFlag && repeat.Reward is {Items:[var paid]} &&
                  paid.ItemId==award && paid.Count==count && Fingerprint()==before && runs.Revision==revision,
                  "Replay paid a second reward");
            bool denied=false;
            try { _=Again((option+1)%4); }
            catch(RuleException e) when(e.Code=="operation-conflict") { denied=true; }
            Check(denied && Fingerprint()==before && runs.Revision==revision,"Different choice reused settlement");
        }
        Replayed();
        Reject("already settled",claim);
        Reload();
        Replayed();
        Reject("duplicate report after reload",claim);
        At(plans[id][0]);
        Reject("completed quest",Message(id,plans[id][0]));
    }
    private void ContinueChain()
    {
        int next=id+1;
        foreach(var step in plans[next])
        {
            if(step.Op=="emote")
            {
                At(step);
                Check(host.OnEmote(30,$"placed:{step.Npc}:{step.Instance}")!=null,"Follow-up target rejected");
            }
            else Play(next,step);
        }
        Reload();
        Check(Snapshot().Completed.Contains(id) && Snapshot().Completed.Contains(next) &&
            Career().RewardedQuestIds.Contains(next) && !Snapshot(Peer).Completed.Contains(id),
            "Follow-up quest did not complete independently");
    }
}
