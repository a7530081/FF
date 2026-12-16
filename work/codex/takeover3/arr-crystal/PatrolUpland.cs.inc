// Exercise the supplied, default-off settlement on the same synthetic character.
// The NPC at the shared position and the victory receipt remain assumptions.
void VerifyUpland(Func<R> open,int attempt)
{
    void Assert93(bool ok,string why){
        if(!ok)throw new InvalidDataException($"67193 attempt {attempt}: {why}");
    }
    int[] options=[10614,10632,10644,10650,5667];
    int pick=(attempt-1)%options.Length;
    var key=new R.RouteKey("offline","10",67193,attempt);
    var win=new BattleTransition.Event(key,1,1012416,4,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",
        112,422,485,555,"ask93","won93",true,true,true,false,true,true,null,null);
    var path=new R.UplandHistory(win,5860084,2,399,0,false,true,true,"report93",555,399,true,
        1012418,5860088,5,7,0,false,true,true,false,false);
    var claim=new R.UplandClaim(key,555,"report93","claim93",1012097,5864082,478,7,9,pick,options[pick],
        pick<4,true,true,true,true,false);
    var proof=new R.UplandLedger(path,claim,true,true,true,true,true);
    var ticket=Op();
    string Progress93(R svc)=>JsonSerializer.Serialize(svc.GetCharacter("offline","10").Career.Progress);
    string startXP,paidXP,receipt;
    InventorySnapshot before;
    int[] prior;
    using(var svc=open()){
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        Assert93(prior.Contains(67192) && log.Active.Single() is {Quest:67193,Seq:1},"handoff");
        startXP=Progress93(svc);
        before=svc.GetInventorySnapshot(Op());
        Assert93(svc.UplandSettlement(ticket,key,claim.EventId,pick,_=>throw new Exception("disabled read")).Reason=="off","off");
        foreach(var bad in new[]{path with {BattleNpcLevel=5864081},
            path with {BattleNpcLevel=5860158,EntrySlot=3,Victory=win with {Target=2005422}},
            path with {Victory=win with {Won=false}},path with {Instance=556},path with {Arrived=false},
            path with {Consumed=true},path with {ReportLevel=5860084}}){
            var no=svc.UplandSettlement(Op(),key,claim.EventId,pick,_=>proof with {Path=bad},true);
            Assert93(!no.Accepted && !no.Cleared && no.Reward==null,"invalid history");
        }
        var now=svc.GetInventorySnapshot(Op());
        Assert93(startXP==Progress93(svc) && now.Gil==before.Gil && now.Slots.SequenceEqual(before.Slots)
            && svc.GetQuestSnapshot(Op()).Active.Single() is {Quest:67193,Seq:1},"rejection mutated state");
        var result=svc.UplandSettlement(ticket,key,claim.EventId,pick,_=>proof,true);
        Assert93(result.Accepted && result.Cleared && result.Reward?.Gil==760 && result.Reward.Exp>0 &&
            result.Reward.Items.SequenceEqual([new QuestRewardItemDef(claim.Item,1)]),"settlement "+result.Reason);
        receipt=JsonSerializer.Serialize(result);
        paidXP=Progress93(svc);
        Assert93(paidXP!=startXP,"no experience");
    }
    using(var svc=open()){
        var retry=svc.UplandSettlement(ticket,key,claim.EventId,pick,_=>throw new Exception("retry read"),true);
        Assert93(JsonSerializer.Serialize(retry)==receipt,"receipt changed");
        foreach(var (k,id,choice) in new[]{(key,claim.EventId,(pick+1)%5),(key,"other93",pick),
                (key with {Attempt=attempt+1},claim.EventId,pick)}){
            try{
                svc.UplandSettlement(ticket,k,id,choice,_=>proof,true);
                throw new InvalidDataException("67193 ticket reused with changed input");
            }catch(RuleException e) when(e.Code=="operation-conflict"){}
        }
        Assert93(!svc.UplandSettlement(Op(),key,claim.EventId,pick,_=>proof,true).Accepted,"duplicate");
        var now=svc.GetInventorySnapshot(Op());
        Assert93(now.Gil==before.Gil+760 && Progress93(svc)==paidXP,"duplicate payout");
        foreach(int item in options)foreach(bool hq in new[]{true,false}){
            long Quantity93(InventorySnapshot bag)=>bag.Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>(long)x.Quantity);
            Assert93(Quantity93(now)-Quantity93(before)==(item==claim.Item && hq==(pick<4)?1:0),"quality or count");
        }
        var log=svc.GetQuestSnapshot(Op());
        Assert93(!log.Active.Any() && log.Completed.Order().SequenceEqual(prior.Append(67193).Order()),"history");
    }
}
