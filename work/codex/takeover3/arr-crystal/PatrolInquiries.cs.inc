// Same synthetic character as 67142. Evidence supplied by the three-inquiries fixture.
void VerifyInquiries(Func<R> open,int permutation,int attempt)
{
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67143 {permutation}/{attempt}: {why}");
    }
    void Reject(QuestOutcome r)=>Require(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");
    int credited=0,paid=0;
    int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
    var order=orders[permutation];
    var path=JsonSerializer.Deserialize<R.ThreeInquiriesPath>(File.ReadAllText("inquiries.json"))!;
    Require(path.Id==67143 && path.Group==1 && path.Field=="UI8AL" && path.Gil==438 && path.Options.Length==0,"plan");
    Require(path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,1,1,255]) &&
            path.Steps.Select(x=>x.Actor.Npc).SequenceEqual([1012765,1011910,1013435,1013436,1012283]),"contacts");
    var team=path.Steps.Where(s=>s.Stage==path.Group).ToArray();
    Require(team.Length==3 && team.Select(x=>x.Actor.Npc).Distinct().Count()==3,"three different contacts");
    var steps=path.Steps.Take(path.Group).Concat(order.Select(j=>team[j])).Append(path.Steps.Last()).ToArray();
    var k=new R.RouteKey("offline","10",path.Id,attempt);
    R.RouteLedger? host=null;
    R.ThreeInquiriesObservation? trace=null;
    R.ThreeInquiriesCredit? proof=null,last=null;
    R Open(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachThreeInquiries((x,s)=>trace);
        svc.AttachThreeInquiriesLedger((x,s)=>proof);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        Require(svc.GetQuestSnapshot(Op()).Completed.Contains(67142),"previous");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<steps.Length;i++){
        var s=steps[i];
        int stage=s.Stage;
        bool end=stage==255,group=stage==path.Group,guard=!end && !group && s.Has;
        int before=i-path.Group;
        int? choice=end?-1:null;
        host=new(k,stage,null,null,null);
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.ThreeInquiriesObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,choice,end?true:null,end?true:null,attempt*100+i);
        int hint=before;
        var valid=group?new R.ThreeInquiriesCredit(k,stage,s.Actor,good.EventId,s.Scenes.Last(),
            path.Field,before,before+1,true,true,true,false,s.Bit,s.Hint,hint,false):null;
        var op=Op();
        trace=good;proof=valid;
        using(var svc=Open()){
            Reject(svc.ThreeInquiriesVisit(Op(),k,stage,v,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {EntryAL=3},good with {Flag1=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                Reject(svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true));
            }
            trace=good with {Choice=path.Options.Length};
            Reject(svc.ThreeInquiriesVisit(Op(),k,stage,v,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                Reject(svc.ThreeInquiriesVisit(Op(),k,stage,bad,choice,true));
            if(valid!=null){
                var wrong=path.Field=="UI8AH"?"UI8AL":"UI8AH";
                foreach(var bad in new R.ThreeInquiriesCredit?[]{null,last,valid with {Key=k with {Attempt=attempt+1}},
                    valid with {Stage=255},valid with {Scene=999},valid with {EventId=9999},
                    valid with {Actor=s.Actor with {Slot=77}},valid with {Actor=team[(s.Bit)%3].Actor},
                    valid with {Field=wrong},valid with {After=before+2},valid with {Active=null},
                    valid with {Fresh=false},valid with {Cancelled=true},valid with {Synced=false},
                    valid with {Bit=0},valid with {Hint=null},valid with {HintBefore=3},valid with {AlreadyFlagged=true}}){
                    proof=bad;
                    var no=svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true);
                    Reject(no);Require(no.Reason=="unconfirmed-credit","receipt");
                }
                int other=(before+1)%3;
                proof=valid with {Before=other,After=other+1,HintBefore=other};
                var stale=svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true);
                Reject(stale);Require(stale.Reason=="stale-inquiry","stale");
                proof=valid;last=valid;
            }
            var snap=svc.GetInventorySnapshot(Op());
            Require(snap.Gil==balance,"early");
            var ok=svc.ThreeInquiriesVisit(op,k,stage,v,choice,true);
            Require(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason}");
            if(group){
                if(before<2)Require(ok.Entry!.Counters[path.Field]==before+1,"partial count");
                else Require(ok.Entry!.Seq==255,"third distinct contact");
                credited++;
            }
            if(end)paid++;
        }
        using(var svc=Open()){
            Require(svc.ThreeInquiriesVisit(op,k,stage,v,choice,true).Accepted,"retry");
            Reject(svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true));
            if(valid!=null && before<2){
                trace=good with {EventId=good.EventId+90};
                proof=valid with {Before=before+1,After=before+2,EventId=trace.EventId,HintBefore=before+1};
                Reject(svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Require(inv.Gil==balance+(end?path.Gil:0),"gil");
        }
    }
    using var final=Open();
    var saved=final.GetQuestSnapshot(Op());
    Require(credited==3 && paid==1 && saved.Completed.Contains(67143) &&
            !saved.Active.Any(x=>x.Quest==67143) && final.GetInventorySnapshot(Op()).Gil==balance+438,"settlement");
}
