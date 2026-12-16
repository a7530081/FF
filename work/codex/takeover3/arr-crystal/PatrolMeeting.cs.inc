// Simulated scene receipts from meetings/Probe.cs. Continue after 67180 without seeding progress.
void VerifyMeeting(Func<R> open,int attempt)
{
    void MeetingCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"67181 attempt {attempt}: {why}");
    }
    void MeetingNo(QuestOutcome r)=>MeetingCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"unexpected credit");
    var path=JsonSerializer.Deserialize<R.MeetingHWPath>(File.ReadAllText("meeting81.json"))!;
    MeetingCheck(attempt is >=1 and <=30 && path.Id==67181 && path.Level==57 && path.Gil==564 &&
        path.Prior.SequenceEqual([67180]) && path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,2,255]) &&
        path.Steps.Select(x=>x.Actor.Level).SequenceEqual([5858838,5858869,5859260,5859272]) &&
        path.Steps.SelectMany(x=>x.Scenes).SequenceEqual([0,1,4,6,10]) &&
        path.Steps.SelectMany(x=>x.Movies).SequenceEqual([865,866]) &&
        path.Steps.All(x=>x.Menu==0 && x.Actor.Area==401),"plan");
    var k=new R.RouteKey("offline","10",path.Id,attempt);
    R.RouteLedger? host=null;
    R.MeetingHWObservation? trace=null;
    R.MeetingHWReceipt? proof=null,previous=null;
    R OpenMeeting(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==k.Quest?host:null);
        svc.AttachMeetingHW((x,s)=>x==k && s==trace?.Stage?trace:null);
        svc.AttachMeetingHWReceipt((x,s)=>x==k && s==trace?.Stage?proof:null);
        return svc;
    }
    long balance;
    int[] completed;
    int answer=0,crossStage=0;
    using(var svc=OpenMeeting()){
        var history=svc.GetQuestSnapshot(Op());
        completed=history.Completed.ToArray();
        MeetingCheck(!history.Active.Any() && completed.Contains(67180) && !completed.Contains(k.Quest),"prior");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?-1:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.MeetingHWObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,attempt*100+i);
        var expected=new R.MeetingHWReceipt(k,stage,s.Actor,good.EventId,s.Scenes.Last(),menu,true,true,false,
            end || stage==0?null:1,end || stage==0?null:true);
        var op=Op();
        using(var svc=OpenMeeting()){
            trace=good;
            void Reject(R.MeetingHWReceipt? bad){
                proof=bad;
                var result=svc.MeetingHWVisit(Op(),k,stage,v,menu,choice,true);
                MeetingNo(result);
                MeetingCheck(result.Reason=="missing-meeting-receipt","receipt gate");
            }
            Reject(null);
            foreach(var bad in new[]{expected with {Key=k with {Attempt=attempt+1}},expected with {Stage=88},
                expected with {Actor=s.Actor with {Slot=99}},expected with {EventId=good.EventId+1},
                expected with {Scene=99},expected with {Dispatched=null},expected with {Fresh=false},
                expected with {Cancelled=true},expected with {AfterAL=0},expected with {Synced=false}})
                Reject(bad);
            if(menu!=null)Reject(expected with {Answer=3-menu});
            if(previous!=null){
                Reject(previous);
                Reject(expected with {Actor=previous.Actor});
                Reject(expected with {EventId=previous.EventId});
                crossStage++;
            }
            if(s.Kind=="unresolved"){
                Reject(expected with {AfterAL=null});
                Reject(expected with {Synced=null});
                var prior=path.Steps[i-1];
                trace=good with {Actor=prior.Actor};
                proof=expected with {Actor=prior.Actor};
                MeetingNo(svc.MeetingHWVisit(Op(),k,stage,v with {Target=prior.Actor},menu,choice,true));
                trace=good;
            }
            proof=expected;
            previous=expected;
            MeetingNo(svc.MeetingHWVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                MeetingCheck(bad!=good,"invalid negative fixture");trace=bad;
                MeetingNo(svc.MeetingHWVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};MeetingNo(svc.MeetingHWVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};MeetingNo(svc.MeetingHWVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=0};MeetingNo(svc.MeetingHWVisit(Op(),k,stage,v,menu,0,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                MeetingNo(svc.MeetingHWVisit(Op(),k,stage,bad,menu,choice,true));
            MeetingCheck(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.MeetingHWVisit(op,k,stage,v,menu,choice,true);
            MeetingCheck(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
        }
        using(var svc=OpenMeeting()){
            MeetingCheck(svc.MeetingHWVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            MeetingNo(svc.MeetingHWVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            MeetingCheck(inv.Gil==balance+(end?path.Gil:0),"gil");
            var history=svc.GetQuestSnapshot(Op());
            MeetingCheck(history.Completed.Order().SequenceEqual((end?completed.Append(k.Quest):completed).Order()),"history");
            MeetingCheck(end?!history.Active.Any():history.Active.Single().Quest==k.Quest &&
                history.Active.Single().Seq==path.Steps[i+1].Stage,"saved stage");
        }
    }
    MeetingCheck(crossStage==3,"stale receipt coverage");
}
