// Same synthetic character after the five conversations. Scene dispatch remains simulated.
void VerifyNorth60(Func<R> open,int attempt)
{
    void NorthCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67160 attempt {attempt}: {why}");
    }
    void NorthDenied(QuestOutcome r)=>NorthCheck(!r.Accepted && !r.Cleared && r.Entry==null && r.Reward==null,"unexpected credit");
    var path=JsonSerializer.Deserialize<R.NorthernTalkPath>(File.ReadAllText("north60.json"))!;
    NorthCheck(path.Id==67160 && path.Level==54 && path.Prior.SequenceEqual([67159]) && path.Gil==455 &&
        path.Options.Length==0 && path.Fixed.Length==0 && path.Factor==400,"plan");
    NorthCheck(path.Steps.Select(s=>s.Stage).SequenceEqual([0,1,2,255]) &&
        path.Steps.Select(s=>s.Actor.Npc).SequenceEqual([1012078,1012664,1013589,1012682]) &&
        path.Steps.SelectMany(s=>s.Scenes).SequenceEqual([0,1,9,17,25]) &&
        path.Steps[2].Bound.Select(b=>b.Level).SequenceEqual([5888314,5888313,5858496,5858217,5888400]),"contacts");
    var k=new R.RouteKey("offline","10",67160,attempt);
    int[] prior;
    long balance;
    using(var svc=open())
    {
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        NorthCheck(!log.Active.Any() && prior.Contains(67159) && !prior.Contains(k.Quest),"history");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    foreach(var s in path.Steps)
    {
        int stage=s.Stage;
        bool end=stage==255;
        int? choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.NorthernTalkObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            end?null:0,null,end?null:false,null,choice,end?true:null,end?true:null);
        R.NorthernTalkObservation? trace=null;
        R OpenNorth()
        {
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==k.Quest?new(k,stage,null,null,null):null);
            svc.AttachNorthernTalk((key,seq)=>key==k && seq==stage?trace:null);
            return svc;
        }
        var op=Op();
        using(var svc=OpenNorth())
        {
            NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v,null,choice,true));
            foreach(var bad in new[]{good with {Key=k with {Attempt=attempt+1}},good with {Stage=97},
                good with {Eligible=null},good with {Success=false},good with {Cancelled=true},good with {Arrived=null},
                good with {Scenes=[]},good with {Films=[823]},good with {AL=1},good with {Flag=true},
                good with {Completed=false},good with {Reward=false}})
            {
                trace=bad;
                NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v,null,choice,true));
            }
            trace=good with {Choice=0};
            NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v,null,0,true));
            trace=good;
            NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v,null,choice));
            foreach(var bad in new[]{v with {Target=s.Actor with {Area=398}},v with {Target=s.Actor with {Slot=99}},
                v with {Target=s.Actor with {Level=0}},v with {Cancelled=true},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,bad,null,choice,true));
            if(stage==2)
                NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v with {Cast=v.Cast with {Bound=s.Bound[..2]}},null,choice,true));
            NorthCheck(svc.GetInventorySnapshot(Op()).Gil==balance,"early payout");
            var ack=svc.NorthernTalkVisit(op,k,stage,v,null,choice,true);
            NorthCheck(ack.Accepted && (end?ack.Cleared && ack.Reward?.Gil==455:ack.Entry?.Seq==(stage==2?255:stage+1)),
                $"stage {stage}: {ack.Reason}");
        }
        using(var svc=OpenNorth())
        {
            NorthCheck(svc.NorthernTalkVisit(op,k,stage,v,null,choice,true).Accepted,"retry");
            NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v,null,choice,true));
            var log=svc.GetQuestSnapshot(Op());
            NorthCheck(log.Completed.Order().SequenceEqual((end?prior.Append(k.Quest):prior).Order()),"saved history");
            NorthCheck(end?!log.Active.Any():log.Active.Single().Quest==k.Quest && log.Active.Single().Seq==(stage==2?255:stage+1),"saved stage");
            NorthCheck(svc.GetInventorySnapshot(Op()).Gil==balance+(end?455:0),"saved gil");
        }
    }
}
