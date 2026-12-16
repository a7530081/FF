// Existing command-room probe with a synthetic arrival proof on the same character as 67138.
void VerifyRoom(Func<R> open,int attempt)
{
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67139 attempt {attempt}: {why}");
    }
    void Refused(QuestOutcome r)=>Require(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");
    int guarded=0,stale=0,failedRewards=0,settled=0;
    var path=JsonSerializer.Deserialize<R.CommandRoomPath>(File.ReadAllText("room.json"))!;
    Require(path.Id==67139 && path.Prior.SequenceEqual([67138]) && path.Level==51 && path.Gil==610 &&
            path.Fixed.Length==0 && path.Options.Length==0,"plan");
    Require(path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,2,255]) && path.Steps[2].Gate &&
            path.Steps[2].Scenes.SequenceEqual([8,9]) && path.Steps[2].Movies.SequenceEqual([805]),"gate");
    var k=new R.RouteKey("offline","10",path.Id,attempt);
    R.RouteLedger? host=null;
    R.CommandRoomObservation? trace=null;
    var ledger=new Dictionary<string,R.CommandRoomProof>();
    R Open(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachCommandRoom((x,s)=>trace);
        svc.AttachCommandRoomLedger(id=>ledger.GetValueOrDefault(id));
        return svc;
    }
    long balance;
    using(var svc=Open()){
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?-1:null;
        var op=Op();
        R.CommandRoomProof? proof=s.Gate?new(k,op.Id,stage,s.Actor,attempt+100L,s.Scenes[0],s.Scenes[1],s.Movies.Single(),
            true,true,true,true,0,false,1):null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.CommandRoomObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            op.Id,proof);
        using(var svc=Open()){
            void Reject(R.CommandRoomObservation bad){
                trace=bad;
                Refused(svc.CommandRoomVisit(op,k,stage,v,menu,choice,true));
            }
            if(proof!=null){
                Reject(good); // no ledger
                ledger[op.Id]=proof with {Event=proof.Event+1};
                Reject(good);stale++;
                const int other=67169;
                foreach(var bad in new[]{proof with {Key=k with {Quest=other}},proof with {Key=k with {Attempt=attempt+1}},
                       proof with {Op="old"},proof with {Stage=99},proof with {Trigger=s.Actor with {Slot=0}},
                       proof with {Trigger=s.Actor with {Level=5862870}},
                       proof with {Event=0},proof with {Agreed=false},proof with {Agreed=null},
                       proof with {Dispatched=null},proof with {Dispatched=false},proof with {Played=false},
                       proof with {RoomArrived=null},proof with {Prompt=-1},proof with {MovieScene=-1},
                       proof with {Film=836},proof with {BeforeAL=1},
                       proof with {Flag1=true},proof with {AfterAH=null},proof with {AfterAH=0}}){
                    ledger[op.Id]=bad;
                    Reject(good with {Evidence=bad});
                }
                ledger[op.Id]=proof with {};
                Reject(good with {Evidence=null});
                Reject(good with {Confirmed=null});
                Reject(good with {Confirmed=false,Cancelled=true});
                guarded++;
            }
            if(end){Reject(good with {Reward=false,Completed=null});failedRewards++;}
            Reject(good with {Op="unrelated"});
            trace=good;
            Refused(svc.CommandRoomVisit(op,k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Require(bad!=good,"invalid negative fixture");trace=bad;
                Refused(svc.CommandRoomVisit(op,k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};Refused(svc.CommandRoomVisit(op,k,stage,v,5,choice,true));
            trace=good with {Answer=0};Refused(svc.CommandRoomVisit(op,k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};Refused(svc.CommandRoomVisit(op,k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                Refused(svc.CommandRoomVisit(op,k,stage,bad,menu,choice,true));
            Require(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.CommandRoomVisit(op,k,stage,v,menu,choice,true);
            Require(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)settled++;
        }
        using(var svc=Open()){
            Require(svc.CommandRoomVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            var repeat=Op();
            var later=proof==null?null:proof with {Op=repeat.Id,Event=proof.Event+1};
            if(later!=null)ledger[repeat.Id]=later;
            trace=good with {Op=repeat.Id,Evidence=later};
            Refused(svc.CommandRoomVisit(repeat,k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Require(inv.Gil==balance+(end?path.Gil:0),"gil");
        }
    }
    Require(guarded==1 && stale==1 && failedRewards==1 && settled==1,"coverage");
    using var final=Open();
    var saved=final.GetQuestSnapshot(Op());
    Require(saved.Completed.Contains(67139) && !saved.Active.Any(x=>x.Quest==67139),"completion");
    Require(final.GetInventorySnapshot(Op()).Gil-balance==610,"persisted payment");
}
