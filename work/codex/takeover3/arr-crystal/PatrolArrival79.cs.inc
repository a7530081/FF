// Same synthetic character after 67178. Arrival and movie observations are simulated.
void VerifyArrival79(Func<R> open,int attempt)
{
    void ArrivalCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67179 attempt {attempt}: {why}");
    }
    void ArrivalNo(QuestOutcome r)=>ArrivalCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"unexpected credit");
    var path=JsonSerializer.Deserialize<R.AetherArrivalPath>(File.ReadAllText("arrival79.json"))!;
    ArrivalCheck(attempt is >=1 and <=30 && path.Id==67179 && path.Prior.SequenceEqual([67178]) &&
        path.Level==57 && path.Gil==533 && path.Fixed.Length==0 && path.Options.Length==0 &&
        path.Steps.All(x=>x.Menu==0) && path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,2,3,255]) &&
        path.Steps[2].Gate && path.Steps[2].Actor.Slot==4 && path.Steps[3].Actor.Slot==11 &&
        path.Steps[3].Movies.SequenceEqual([864]),"plan");
    var k=new R.RouteKey("offline","10",path.Id,attempt);
    R.RouteLedger? host=null;
    R.AetherArrivalObservation? trace=null;
    R OpenArrival79(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==k.Quest?host:null);
        svc.AttachAetherArrival((x,s)=>x==k?trace:null);
        return svc;
    }
    long balance;
    int[] prior;
    using(var svc=OpenArrival79()){
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        ArrivalCheck(!log.Active.Any() && prior.Contains(67178) && !prior.Contains(67179),"handoff");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has,move=stage==3;
        host=new(k,stage,null,null,null);
        int? choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),null,true,true,true,false);
        var good=new R.AetherArrivalObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,null,choice,end?true:null,end?true:null,
            null,null,null,move?401:null,move?10:null,move?true:null,move?true:null);
        var op=Op();
        using(var svc=OpenArrival79()){
            void Reject(R.AetherArrivalObservation? bad){
                trace=bad;
                ArrivalNo(svc.AetherArrivalVisit(Op(),k,stage,v,null,choice,true));
            }
            Reject(null);
            if(move){
                Reject(good with {Destination=null});Reject(good with {Destination=s.Actor.Area});
                Reject(good with {TransferSlot=null});Reject(good with {TransferSlot=11});
                Reject(good with {Dispatched=false});Reject(good with {ActiveSource=null});
                Reject(good with {Stage=stage-1});Reject(good with {Films=[]});
            }else Reject(good with {Destination=418});
            if(s.Gate)Reject(good with {Confirmed=null});
            foreach(var bad in new[]{good with {Key=k with {Attempt=attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=11},good with {Confirmed=false},good with {Flag=true},
                good with {Reward=false},good with {Completed=false}})Reject(bad);
            trace=good with {Answer=5};ArrivalNo(svc.AetherArrivalVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Choice=0};ArrivalNo(svc.AetherArrivalVisit(Op(),k,stage,v,null,0,true));
            trace=good;
            ArrivalNo(svc.AetherArrivalVisit(Op(),k,stage,v,null,choice));
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=10196390}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                ArrivalNo(svc.AetherArrivalVisit(Op(),k,stage,bad,null,choice,true));
            ArrivalCheck(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.AetherArrivalVisit(op,k,stage,v,null,choice,true);
            ArrivalCheck(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"stage {stage} {ok.Reason}");
        }
        using(var svc=OpenArrival79()){
            ArrivalCheck(svc.AetherArrivalVisit(op,k,stage,v,null,choice,true).Accepted,"retry");
            ArrivalNo(svc.AetherArrivalVisit(Op(),k,stage,v,null,choice,true));
            ArrivalCheck(svc.GetInventorySnapshot(Op()).Gil==balance+(end?path.Gil:0),"gil");
            var log=svc.GetQuestSnapshot(Op());
            ArrivalCheck(log.Completed.Order().SequenceEqual((end?prior.Append(67179):prior).Order()),"history");
            ArrivalCheck(end?!log.Active.Any():log.Active.Single().Quest==67179 &&
                log.Active.Single().Seq==path.Steps[i+1].Stage,"saved stage");
        }
    }
}
