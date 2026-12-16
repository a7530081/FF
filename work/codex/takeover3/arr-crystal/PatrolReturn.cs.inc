// Continue the multi-talk proposal from the same synthetic 67131 settlement.
void VerifyReturn(Func<R> open,int attempt,int pick)
{
    var path=JsonSerializer.Deserialize<R.NorthernTalkPath>(File.ReadAllText("return.json"))!;
    var key=new R.RouteKey("offline","10",67132,attempt);
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67132 {attempt}/{pick} {why}");
    }
    Require(path.Id==67132 && path.Prior.SequenceEqual([67131]) && path.Gil==461 && path.Fixed.Length==0,"plan");
    Require(path.Options.Select(x=>x.Id).SequenceEqual([5677,5682,5717]) &&
            path.Options.All(x=>x.Count==1 && !x.Hq) && pick is >=0 and <3,"choices");
    Require(path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,2,255]) &&
            path.Steps.Select(x=>x.Actor.Npc).SequenceEqual([1012368,1011952,1012375,1012329]) &&
            path.Steps.All(x=>x.Has && !x.Gate && x.Menu==0),"steps");
    InventorySnapshot before;
    using(var svc=open())before=svc.GetInventorySnapshot(Op());
    foreach(var s in path.Steps)
    {
        bool end=s.Stage==255;
        int? choice=end?pick:null;
        var visit=new R.SceneVisit(key,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.NorthernTalkObservation(key,s.Stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            end?null:0,null,end?null:false,null,choice,end?true:null,end?true:null);
        R Attach()
        {
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>new(key,s.Stage,null,null,null));
            svc.AttachNorthernTalk((x,t)=>good);
            return svc;
        }
        void Deny(QuestOutcome result)
        {
            Require(!result.Accepted && !result.Cleared && result.Reward==null && result.Entry==null,"credited "+s.Stage);
        }
        var op=Op();
        using(var svc=Attach())
        {
            Deny(svc.NorthernTalkVisit(Op(),key,s.Stage,visit,null,choice));
            foreach(var bad in new[]{visit with {Cancelled=true},visit with {Target=s.Actor with {Slot=77}},
                visit with {Target=s.Actor with {Level=0}},visit with {Target=s.Actor with {Area=999}},
                visit with {Cast=visit.Cast with {Created=[1]}},visit with {Cast=visit.Cast with {Bound=[s.Actor]}}})
                Deny(svc.NorthernTalkVisit(Op(),key,s.Stage,bad,null,choice,true));
            foreach(var bad in new[]{good with {Key=key with {Attempt=attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=4},good with {Confirmed=false},good with {Flag=true},
                good with {Reward=false},good with {Completed=false},good with {Answer=0},good with {Answer=4},good with {Choice=3}})
            {
                svc.AttachNorthernTalk((x,t)=>bad);
                Deny(svc.NorthernTalkVisit(Op(),key,s.Stage,visit,bad.Answer,bad.Choice,true));
            }
        }
        using(var svc=Attach())
        {
            var active=svc.GetQuestSnapshot(Op()).Active.SingleOrDefault(x=>x.Quest==67132);
            Require(s.Stage==0?active==null:active?.Seq==s.Stage,"progress after rejection");
            Require(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
            var result=svc.NorthernTalkVisit(op,key,s.Stage,visit,null,choice,true);
            Require(result.Accepted && (end?result.Cleared && result.Reward?.Gil==461:result.Entry?.Seq==(s.Stage==2?255:s.Stage+1)),
                $"stage {s.Stage} {result.Reason}");
        }
        using(var svc=Attach())
        {
            Require(svc.NorthernTalkVisit(op,key,s.Stage,visit,null,choice,true).Accepted,"retry");
            Deny(svc.NorthernTalkVisit(Op(),key,s.Stage,visit,null,choice,true));
        }
    }
    VerifySettlement(open,before,461,[5677,5682,5717],pick,false);
}
