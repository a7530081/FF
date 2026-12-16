// The same synthetic character continues through the two journeys. Film dispatch is simulated.
void VerifyNorth87(Func<R> open,int id,int attempt)
{
    void NorthCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"{id} attempt {attempt}: {why}");
    }
    void NorthDenied(QuestOutcome r)=>NorthCheck(!r.Accepted && !r.Cleared && r.Entry==null && r.Reward==null,"unexpected credit");
    NorthCheck(id is 67187 or 67188 && attempt is >=1 and <=30,"inputs");
    bool first=id==67187;
    var path=JsonSerializer.Deserialize<R.NorthernTalkPath[]>(File.ReadAllText("north87.json"))!.Single(x=>x.Id==id);
    int payout=first?1790:720;
    NorthCheck(path.Level==57 && path.Prior.SequenceEqual([id-1]) && path.Gil==payout &&
        path.Options.Length==0 && path.Fixed.Length==0 && path.Factor==400,"plan");
    NorthCheck(path.Steps.All(s=>s.Has && !s.Gate && s.Menu==0) &&
        path.Steps.Select(s=>s.Stage).SequenceEqual(first?[0,1,2,255]:[0,1,2,3,255]) &&
        path.Steps.Select(s=>s.Actor.Level).SequenceEqual(first?[5860537,5859799,5859813,5859824]:[5859824,3877984,5916153,4254780,5859940]) &&
        path.Steps.SelectMany(s=>s.Scenes).SequenceEqual(first?[0,1,3,5,6,7,11]:[0,1,3,4,8,12,13,15]) &&
        path.Steps.SelectMany(s=>s.Movies).SequenceEqual(first?[875,876]:[877,878]),"contacts");
    var k=new R.RouteKey("offline","10",id,attempt);
    int[] prior;
    long balance;
    using(var svc=open())
    {
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        NorthCheck(!log.Active.Any() && prior.Contains(id-1) && !prior.Contains(k.Quest),"history");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    foreach(var s in path.Steps)
    {
        int stage=s.Stage;
        bool end=stage==255;
        int next=stage==(first?2:3)?255:stage+1;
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
            if(s.Bound.Length>0)
                NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v with {Cast=v.Cast with {Bound=s.Bound[..^1]}},null,choice,true));
            if(s.Movies.Length>0){
                trace=good with {Films=[]};
                NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v,null,choice,true));
                trace=good;
            }
            if(s.Made.Length>0)
                NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v with {Cast=v.Cast with {Created=[]}},null,choice,true));
            NorthCheck(svc.GetInventorySnapshot(Op()).Gil==balance,"early payout");
            var ack=svc.NorthernTalkVisit(op,k,stage,v,null,choice,true);
            NorthCheck(ack.Accepted && (end?ack.Cleared && ack.Reward?.Gil==payout:ack.Entry?.Seq==next),
                $"stage {stage}: {ack.Reason}");
        }
        using(var svc=OpenNorth())
        {
            NorthCheck(svc.NorthernTalkVisit(op,k,stage,v,null,choice,true).Accepted,"retry");
            NorthDenied(svc.NorthernTalkVisit(Op(),k,stage,v,null,choice,true));
            var log=svc.GetQuestSnapshot(Op());
            NorthCheck(log.Completed.Order().SequenceEqual((end?prior.Append(k.Quest):prior).Order()),"saved history");
            NorthCheck(end?!log.Active.Any():log.Active.Single().Quest==k.Quest && log.Active.Single().Seq==next,"saved stage");
            NorthCheck(svc.GetInventorySnapshot(Op()).Gil==balance+(end?payout:0),"saved gil");
        }
    }
}
