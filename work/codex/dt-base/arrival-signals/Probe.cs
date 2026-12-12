#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"arrivalsignal-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.ArrivalSignalPath[]>(File.ReadAllText("arrivalsignal.json"))!;
int matchedStale=0,wrongOrder=0,alternateNpc=0,serial=0,guarded=0,stale=0,failedRewards=0,histories=0;
void Replay(R.ArrivalSignalPath path,bool other){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    var actions=new Dictionary<string,R.ArrivalSignalObservation>();
    var receipts=new Dictionary<string,R.ArrivalSignalProof>();
    var issued=new Dictionary<(R.RouteKey,string),long>();
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"arrivalsignal-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachArrivalSignal(id=>actions.GetValueOrDefault(id),id=>receipts.GetValueOrDefault(id),
            (key,id)=>issued.TryGetValue((key,id),out var evt)?evt:null);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,path.Level,other);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has,history=stage==0 && path.Id==70407;
        host=new(k,stage,null,null,null);
        var op=Op();
        long expected=10000L+serial;
        R.ArrivalSignalProof Capture()=>new(k,op.Id,expected,stage,s.Actor,true,path.Source,s.Actor.Area,1,false,1,
            true,true,s.Scenes[0],s.Movies.Single(),true,true,true,true,s.Scenes[1],true,
            path.Id==70407?[0,8,12,15]:[0,8,12,15,22,24]);
        if(stage==2)issued.Add((k,op.Id),expected);
        R.ArrivalSignalProof? proof=stage==2?Capture():null;
        var bound=history && other?s.Bound[..^1]:s.Bound;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.ArrivalSignalObservation(k,op.Id,stage,s.Actor,true,true,false,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,history?other:null,history?!other:null,end?true:null,end?true:null,proof);
        using(var svc=Open()){
            void Reject(R.ArrivalSignalObservation bad){
                actions[op.Id]=bad;
                No(svc.ArrivalSignalVisit(op,k,stage,v,true));
            }
            No(svc.ArrivalSignalVisit(op,k,stage,v,true));
            if(proof!=null){
                Reject(good);
                receipts[op.Id]=proof with {Event=proof.Event+1};
                Reject(good);stale++;
                foreach(var bad in new[]{proof with {Key=k with {Attempt=99}},proof with {Key=k with {Quest=path.Id==70407?70469:70407}},
                    proof with {Event=0},proof with {Op="earlier"},proof with {Stage=1},proof with {Player=false},
                    proof with {From=proof.Current},proof with {Current=path.Source},proof with {Bit=2},
                    proof with {BeforeFlag=true},proof with {BeforeFlag=null},proof with {AfterAL=0},proof with {AfterAL=16},
                    proof with {Listener=s.Actor with {Slot=s.Actor.Slot+1}},proof with {TransferFinished=false},
                    proof with {Dispatched=null},proof with {MovieScene=99},proof with {Film=3357},
                    proof with {SkipDisabled=false},proof with {SkipEnabled=null},proof with {Played=false},
                    proof with {Ended=false},proof with {Followup=99},proof with {FollowupFinished=false}}){
                    receipts[op.Id]=bad;
                    Reject(good with {Arrival=bad});
                }
                // Both reports agree on an old event number. The prior authorization must disagree.
                receipts[op.Id]=Capture() with {Event=expected-1};
                Reject(good with {Arrival=proof with {Event=expected-1}});
                matchedStale++;
                receipts[op.Id]=Capture();
                issued.Remove((k,op.Id));
                Reject(good);
                issued.Add((k,op.Id),expected);
                foreach(int[]? wrongPc in new int[]?[]{null,[8,0,12,15],[0,8,12],
                    path.Id==70407?[0,8,12,15,22,24]:[0,8,12,22,15,24]}){
                    receipts[op.Id]=Capture() with {MovieTracePC=wrongPc};
                    Reject(good with {Arrival=proof with {MovieTracePC=wrongPc}});
                    wrongOrder++;
                }
                receipts[op.Id]=Capture();
                Check(!ReferenceEquals(receipts[op.Id].MovieTracePC,proof.MovieTracePC),"independent capture");
                Reject(good with {Arrival=null});
                foreach(var wrong in new[]{s.Actor with {Level=path.Marker},path.Steps[1].Actor}){
                    actions[op.Id]=good with {Target=wrong};
                    No(svc.ArrivalSignalVisit(op,k,stage,v with {Target=wrong},true));
                }
                var altTarget=new R.SceneActor(path.Alternative,0,s.Actor.Area,s.Actor.Slot+1);
                receipts[op.Id]=Capture() with {Listener=altTarget};
                actions[op.Id]=good with {Target=altTarget,Arrival=proof with {Listener=altTarget}};
                No(svc.ArrivalSignalVisit(op,k,stage,v with {Target=altTarget},true));
                alternateNpc++;
                receipts[op.Id]=Capture();
                guarded++;
            }
            if(history){
                Reject(good with {Other70406=null});Reject(good with {SystemTalk=other});
                var alt=Op();
                var altCast=v.Cast with {Bound=other?s.Bound:s.Bound[..^1]};
                actions[alt.Id]=good with {Op=alt.Id,Other70406=!other,SystemTalk=other};
                var mismatch=svc.ArrivalSignalVisit(alt,k,stage,v with {Cast=altCast},true);
                No(mismatch);Check(mismatch.Reason=="wrong-70406-history","history");histories++;
                actions[op.Id]=good;
                No(svc.ArrivalSignalVisit(op,k,stage,v with {Cast=altCast},true));
            }else Reject(good with {Other70406=false});
            if(end){Reject(good with {Reward=false,Completed=null});failedRewards++;}
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Op="other"},good with {Stage=77},
                good with {Active=null},good with {Success=false},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {BeforeAL=4},good with {Flag1=true},good with {Completed=false}})
                Reject(bad);
            actions[op.Id]=good;
            No(svc.ArrivalSignalVisit(op,k,stage,v));
            foreach(var bad in new[]{v with {Cancelled=true},v with {Dispatched=false},v with {Target=s.Actor with {Slot=77}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Movies=[888]}}})
                No(svc.ArrivalSignalVisit(op,k,stage,bad,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.ArrivalSignalVisit(op,k,stage,v,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;
        }
        using(var svc=Open()){
            Check(svc.ArrivalSignalVisit(op,k,stage,v,true).Accepted,"retry");
            var repeat=Op();
            var later=proof==null?null:proof with {Op=repeat.Id,Event=proof.Event+1};
            if(later!=null){
                issued.Add((k,repeat.Id),expected+1);
                receipts[repeat.Id]=later with {MovieTracePC=later.MovieTracePC?.ToArray()};
            }
            actions[repeat.Id]=good with {Op=repeat.Id,Arrival=later};
            No(svc.ArrivalSignalVisit(repeat,k,stage,v,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?path.Gil:0),"gil");
        }
    }
}
foreach(var path in paths){
    Replay(path,false);
    if(path.Id==70407)Replay(path,true);
}
Check(histories==2,"both 70406 variants");
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,guarded,stale,failedRewards,histories,matchedStale,wrongOrder,alternateNpc,routes=paths.Length}));
