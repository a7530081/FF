// Adapted from object-routes/Probe.cs. The 2001574 transfer is a synthetic receipt.
void VerifySpring(Func<R> open,int attempt,int pick)
{
    void Require(bool ok,string what)
    {
        if(!ok)throw new InvalidDataException($"67130 {attempt}/{pick}: {what}");
    }
    var path=JsonSerializer.Deserialize<R.HighlandObjectPath>(File.ReadAllText("spring.json"))!;
    Require(path.Id==67130 && path.Prior.SequenceEqual([67129]) && path.Gil==658 && path.Fixed.Length==0,"plan");
    Require(path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,2,3,4,255]) && path.Steps[2].Menu==2,"stages");
    Require(path.Options.Select(x=>x.Id).SequenceEqual([10831,10915,10957,5825]),"rewards");
    var k=new R.RouteKey("offline","10",67130,attempt);
    InventorySnapshot before;
    using(var svc=open())
    {
        before=svc.GetInventorySnapshot(Op());
        Require(svc.QuestAccept(Op(),67131,book.Find(67131)!.IssuerNpc).Reason=="prerequisite","early handoff");
    }
    for(int i=1;i<path.Steps.Length;i++)
    {
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=stage==4,end=stage==255;
        int? menu=stage==2?1+((attempt-1)/4)%2:null,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),null,true,true,true,false);
        var good=new R.HighlandObjectObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            end?null:0,null,end?null:false,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,end?2001574:null,end?1:null,end?true:null,
            null,null,null,null);
        R.HighlandObjectObservation? trace=good;
        R Attach()
        {
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>new(k,stage,null,null,null));
            svc.AttachHighlandObject((x,t)=>trace);
            return svc;
        }
        void Denied(QuestOutcome result)
        {
            Require(!result.Accepted && result.Entry==null && result.Reward==null && !result.Cleared,"credited "+stage);
        }
        var op=Op();
        using(var svc=Attach())
        {
            void Reject(R.HighlandObjectObservation bad)
            {
                trace=bad;
                Denied(svc.HighlandObjectVisit(Op(),k,stage,v,bad.Answer,bad.Choice,true));
            }
            Denied(svc.HighlandObjectVisit(Op(),k,stage,v,menu,choice));
            trace=null;
            Denied(svc.HighlandObjectVisit(Op(),k,stage,v,menu,choice,true));
            if(obj)
            {
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=1});Reject(good with {Active=null});
            }
            if(end)
            {
                Reject(good with {TradeItem=1});Reject(good with {Given=0});Reject(good with {Transferred=null});
            }
            if(stage==2)Reject(good with {Answer=3});
            foreach(var bad in new[]{good with {Key=k with {Attempt=attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},
                good with {Reward=false},good with {Completed=false},good with {Answer=0},good with {Choice=4}})Reject(bad);
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                Denied(svc.HighlandObjectVisit(Op(),k,stage,bad,menu,choice,true));
        }
        using(var svc=Attach())
        {
            Require(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
            Require(svc.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==67130).Seq==stage,"stage after refusal");
            var ok=svc.HighlandObjectVisit(op,k,stage,v,menu,choice,true);
            Require(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==658:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"stage {stage} {ok.Reason}");
        }
        using(var svc=Attach())
        {
            Require(svc.HighlandObjectVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            Denied(svc.HighlandObjectVisit(Op(),k,stage,v,menu,choice,true));
        }
    }
    VerifySettlement(open,before,658,[10831,10915,10957,5825],pick);
}