// Continue the multi-talk proposal from the same synthetic 67133 settlement.
void VerifyAudience(Func<R> open,int attempt)
{
    var path=JsonSerializer.Deserialize<R.NorthernTalkPath>(File.ReadAllText("audience.json"))!;
    var key=new R.RouteKey("offline","10",67134,attempt);
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67134 {attempt} {why}");
    }
    Require(path.Id==67134 && path.Prior.SequenceEqual([67133]) && path.Gil==714 && path.Fixed.Length==0,"plan");
    Require(path.Options.Length==0,"no choice");
    Require(path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,2,255]) &&
            path.Steps.Select(x=>x.Actor.Npc).SequenceEqual([1012381,1013033,1012386,1012387]) &&
            path.Steps.All(x=>x.Has==(x.Stage!=0) && !x.Gate && x.Menu==0),"steps");
    InventorySnapshot before;
    using(var svc=open())before=svc.GetInventorySnapshot(Op());
    foreach(var s in path.Steps)
    {
        bool end=s.Stage==255;
        bool guard=!end && s.Has;
        int? choice=end?-1:null;
        var visit=new R.SceneVisit(key,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),null,true,true,true,false);
        var good=new R.NorthernTalkObservation(key,s.Stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,null,guard?false:null,null,choice,end?true:null,end?true:null);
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
                good with {Reward=false},good with {Completed=false},good with {Answer=0},good with {Answer=4},good with {Choice=0}})
            {
                svc.AttachNorthernTalk((x,t)=>bad);
                Deny(svc.NorthernTalkVisit(Op(),key,s.Stage,visit,bad.Answer,bad.Choice,true));
            }
        }
        using(var svc=Attach())
        {
            var active=svc.GetQuestSnapshot(Op()).Active.SingleOrDefault(x=>x.Quest==67134);
            Require(s.Stage==0?active==null:active?.Seq==s.Stage,"progress after rejection");
            Require(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
            var result=svc.NorthernTalkVisit(op,key,s.Stage,visit,null,choice,true);
            Require(result.Accepted && (end?result.Cleared && result.Reward?.Gil==714:result.Entry?.Seq==(s.Stage==2?255:s.Stage+1)),
                $"stage {s.Stage} {result.Reason}");
        }
        using(var svc=Attach())
        {
            Require(svc.NorthernTalkVisit(op,key,s.Stage,visit,null,choice,true).Accepted,"retry");
            Deny(svc.NorthernTalkVisit(Op(),key,s.Stage,visit,null,choice,true));
        }
    }
    using var final=open();
    var saved=final.GetQuestSnapshot(Op());
    Require(saved.Completed.Contains(67134) && !saved.Active.Any(x=>x.Quest==67134),"completion");
    Require(final.GetInventorySnapshot(Op()).Gil-before.Gil==714,"persisted reward");
}
