// Host visits, movies and command room confirmations are synthetic.
void VerifyTalk67(Func<R> open,int id,int attempt)
{
    void TalkCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"talk {id} attempt {attempt}: {why}");
    }
    void TalkNo(QuestOutcome r)=>TalkCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"unexpected credit");
    TalkCheck(id is 67167 or 67169 && attempt is >=1 and <=30,"inputs");
    var k=new R.RouteKey("offline","10",id,attempt);
    int[] prior;
    long balance;
    using(var svc=open()){
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        TalkCheck(!log.Active.Any() && prior.Contains(id-1) && !prior.Contains(id),"before");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    void Saved(R svc,int next)
    {
        var log=svc.GetQuestSnapshot(Op());
        bool end=next==0;
        TalkCheck(end?!log.Active.Any():log.Active.Single().Quest==id && log.Active.Single().Seq==next,"stage");
        TalkCheck(log.Completed.Order().SequenceEqual((end?prior.Append(id):prior).Order()),"history");
        TalkCheck(svc.GetInventorySnapshot(Op()).Gil==balance+(end?(id==67167?857:1013):0),"balance");
    }
    if(id==67167){
        var path=JsonSerializer.Deserialize<R.IshgardVisitsPath>(File.ReadAllText("talk67.json"))!;
        TalkCheck(path.Id==id && path.Prior==67166 && path.Gil==857 && path.Level==54 &&
            path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,255]) &&
            path.Steps[1].Movies.SequenceEqual([833,834,835]),"plan");
        foreach(var s in path.Steps){
            int stage=s.Stage;
            bool end=stage==255;
            int? choice=end?-1:null;
            int next=end?0:stage==0?1:255;
            var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
            var good=new R.IshgardVisitsObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
                end?null:0,null,null,end?null:false,null,choice,end?true:null,end?true:null);
            var trace=good;
            R OpenVisits(){
                var svc=open();
                svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==id?new(k,stage,null,null,null):null);
                svc.AttachIshgardVisits((x,seq)=>x==k && seq==stage?trace:null);
                return svc;
            }
            var op=Op();
            using(var svc=OpenVisits()){
                TalkNo(svc.IshgardVisitsVisit(Op(),k,stage,v,null,choice));
                foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Success=false},
                    good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},good with {Films=[834,833,835]},
                    good with {Films=[833,834]},good with {AL=3},good with {Reward=false},good with {Completed=false}}){
                    trace=bad;
                    TalkNo(svc.IshgardVisitsVisit(Op(),k,stage,v,null,choice,true));
                }
                trace=good;
                foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                    v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                    v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                    TalkNo(svc.IshgardVisitsVisit(Op(),k,stage,bad,null,choice,true));
                TalkCheck(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
                var ok=svc.IshgardVisitsVisit(op,k,stage,v,null,choice,true);
                TalkCheck(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==857:ok.Entry?.Seq==next),$"stage {stage} {ok.Reason}");
            }
            using(var svc=OpenVisits()){
                TalkCheck(svc.IshgardVisitsVisit(op,k,stage,v,null,choice,true).Accepted,"retry");
                TalkNo(svc.IshgardVisitsVisit(Op(),k,stage,v,null,choice,true));
                Saved(svc,next);
            }
        }
        return;
    }
    var room=JsonSerializer.Deserialize<R.CommandRoomPath>(File.ReadAllText("talk69.json"))!;
    TalkCheck(room.Id==id && room.Prior.SequenceEqual([67168]) && room.Gil==1013 && room.Level==55 &&
        room.Steps.Select(x=>x.Stage).SequenceEqual([0,1,2,3,255]) &&
        room.Steps.Single(x=>x.Gate).Stage==3 && room.Steps[3].Movies.SequenceEqual([836]),"plan");
    var ledger=new Dictionary<string,R.CommandRoomProof>();
    foreach(var s in room.Steps){
        int stage=s.Stage;
        bool end=stage==255;
        int next=end?0:stage==3?255:stage+1;
        int? choice=end?-1:null;
        var op=Op();
        R.CommandRoomProof? proof=s.Gate?new(k,op.Id,stage,s.Actor,100+attempt,12,13,836,
            true,true,true,true,0,false,1):null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.CommandRoomObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            end?null:0,s.Gate?true:null,end?null:false,null,choice,end?true:null,end?true:null,op.Id,proof);
        var trace=good;
        R OpenCommand(){
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==id?new(k,stage,null,null,null):null);
            svc.AttachCommandRoom((x,seq)=>x==k && seq==stage?trace:null);
            svc.AttachCommandRoomLedger(key=>ledger.GetValueOrDefault(key));
            return svc;
        }
        using(var svc=OpenCommand()){
            void Reject(R.CommandRoomObservation bad){
                trace=bad;
                TalkNo(svc.CommandRoomVisit(op,k,stage,v,null,choice,true));
            }
            if(proof!=null){
                Reject(good);
                ledger[op.Id]=proof with {Event=proof.Event+1};
                Reject(good);
                foreach(var bad in new[]{proof with {Key=k with {Quest=67139}},proof with {Key=k with {Attempt=99}},
                    proof with {Op="old"},proof with {Stage=99},proof with {Trigger=s.Actor with {Level=5827491}},
                    proof with {Event=0},proof with {Agreed=false},proof with {Dispatched=null},proof with {Played=false},
                    proof with {RoomArrived=null},proof with {Prompt=-1},proof with {MovieScene=-1},
                    proof with {Film=805},proof with {BeforeAL=1},proof with {Flag1=true},proof with {AfterAH=0}}){
                    ledger[op.Id]=bad;
                    Reject(good with {Evidence=bad});
                }
                ledger[op.Id]=proof;
                Reject(good with {Evidence=null});
                Reject(good with {Confirmed=null});
            }
            foreach(var bad in new[]{good with {Op="old"},good with {Success=false},good with {Arrived=null},
                good with {Cancelled=true},good with {Scenes=[]},good with {Films=[805]},good with {Counter=5},
                good with {Reward=false},good with {Completed=false}})Reject(bad);
            trace=good;
            TalkNo(svc.CommandRoomVisit(op,k,stage,v,null,choice));
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}}})
                TalkNo(svc.CommandRoomVisit(op,k,stage,bad,null,choice,true));
            TalkCheck(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.CommandRoomVisit(op,k,stage,v,null,choice,true);
            TalkCheck(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==1013:ok.Entry?.Seq==next),$"stage {stage} {ok.Reason}");
        }
        using(var svc=OpenCommand()){
            TalkCheck(svc.CommandRoomVisit(op,k,stage,v,null,choice,true).Accepted,"retry");
            var repeat=Op();
            var later=proof==null?null:proof with {Op=repeat.Id,Event=proof.Event+1};
            if(later!=null)ledger[repeat.Id]=later;
            trace=good with {Op=repeat.Id,Evidence=later};
            TalkNo(svc.CommandRoomVisit(repeat,k,stage,v,null,choice,true));
            Saved(svc,next);
        }
    }
}
