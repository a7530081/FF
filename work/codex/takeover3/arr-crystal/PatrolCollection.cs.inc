// Adapted from object-routes/Probe.cs. The 2001578 x3 transfer is synthetic.
void VerifyCollection(Func<R> open,int permutation,int pick)
{
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67141 {permutation}/{pick}: {why}");
    }
    void Refused(QuestOutcome r)=>Require(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");
    var path=JsonSerializer.Deserialize<R.HighlandObjectPath>(File.ReadAllText("collection.json"))!;
    Require(path.Id==67141 && path.Prior.SequenceEqual([67140]) && path.Gil==438 && path.Fixed.Length==0,"plan");
    Require(path.Options.Select(x=>x.Id).SequenceEqual([5677,5672,5667]) &&
            path.Options.All(x=>!x.Hq && x.Count==1) && pick is >=0 and <3,"choices");
    Require(path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,1,1,255]) && path.Steps.All(x=>x.Menu==0),"stages");
    var group=path.Steps[1..4];
    Require(group.Select(x=>x.Actor.Level).SequenceEqual([5853416,5853417,5853418]) &&
            group.Select(x=>x.Actor.Npc).SequenceEqual([2005432,2005433,2005434]) &&
            group.All(x=>x.Kind=="interact-eobj"),"objects");
    string order=new[]{"012","021","102","120","201","210"}[permutation];
    path=path with {Steps=[path.Steps[0],..order.Select(c=>group[c-'0']),path.Steps[4]]};
    var k=new R.RouteKey("offline","10",67141,1+3*permutation+pick);
    R.RouteLedger? host=null;
    R.HighlandObjectObservation? trace=null;
    R Open(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachHighlandObject((x,s)=>trace);
        return svc;
    }
    InventorySnapshot before;
    using(var svc=Open()) before=svc.GetInventorySnapshot(Op());
    long balance=before.Gil;
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=s.Kind=="interact-eobj",end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.HighlandObjectObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            end?2001578:null,end?3:null,end?true:null,null,null,null,null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.HighlandObjectObservation bad){
                trace=bad;
                Refused(svc.HighlandObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(end){
                Reject(good with {TradeItem=1});Reject(good with {Given=2});Reject(good with {Transferred=null});
            }
            trace=good;
            Refused(svc.HighlandObjectVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=k.Attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Require(bad!=good,"invalid negative fixture");trace=bad;
                Refused(svc.HighlandObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};Refused(svc.HighlandObjectVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};Refused(svc.HighlandObjectVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};Refused(svc.HighlandObjectVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                Refused(svc.HighlandObjectVisit(Op(),k,stage,bad,menu,choice,true));
            Require(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.HighlandObjectVisit(op,k,stage,v,menu,choice,true);
            Require(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
        }
        using(var svc=Open()){
            Require(svc.HighlandObjectVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            Refused(svc.HighlandObjectVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                Refused(svc.HighlandObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Require(inv.Gil==balance+(end?path.Gil:0),"gil");

        }
    }
    VerifySettlement(open,before,438,[5677,5672,5667],pick,false);
    using var done=open();
    var snapshot=done.GetQuestSnapshot(Op());
    Require(snapshot.Completed.Contains(67141) && !snapshot.Active.Any(x=>x.Quest==67141),"completion");
}
