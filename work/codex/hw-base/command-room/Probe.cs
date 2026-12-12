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
Operation Op()=>new($"commandroom-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.CommandRoomPath[]>(File.ReadAllText("commandroom.json"))!;
int serial=0,failedRewards=0,guarded=0,stale=0;
void Replay(R.CommandRoomPath path){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.CommandRoomObservation? trace=null;
    var ledger=new Dictionary<string,R.CommandRoomProof>();
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"commandroom-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachCommandRoom((x,s)=>trace);
        svc.AttachCommandRoomLedger(id=>ledger.GetValueOrDefault(id));
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior.Single(),path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?-1:null;
        var op=Op();
        R.CommandRoomProof? proof=s.Gate?new(k,op.Id,stage,s.Actor,n+100,s.Scenes[0],s.Scenes[1],s.Movies.Single(),
            true,true,true,true,0,false,1):null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.CommandRoomObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            op.Id,proof);
        using(var svc=Open()){
            void Reject(R.CommandRoomObservation bad){
                trace=bad;
                No(svc.CommandRoomVisit(op,k,stage,v,menu,choice,true));
            }
            if(proof!=null){
                Reject(good); // no ledger
                ledger[op.Id]=proof with {Event=proof.Event+1};
                Reject(good);stale++;
                var other=path.Id==67139?67169:67139;
                foreach(var bad in new[]{proof with {Key=k with {Quest=other}},proof with {Key=k with {Attempt=99}},
                       proof with {Op="old"},proof with {Stage=99},proof with {Trigger=s.Actor with {Slot=0}},
                       proof with {Trigger=s.Actor with {Level=path.Id==67139?5862870:5827491}},
                       proof with {Event=0},proof with {Agreed=false},proof with {Agreed=null},
                       proof with {Dispatched=null},proof with {Dispatched=false},proof with {Played=false},
                       proof with {RoomArrived=null},proof with {Prompt=-1},proof with {MovieScene=-1},
                       proof with {Film=path.Id==67139?836:805},proof with {BeforeAL=1},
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
            No(svc.CommandRoomVisit(op,k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.CommandRoomVisit(op,k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.CommandRoomVisit(op,k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.CommandRoomVisit(op,k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.CommandRoomVisit(op,k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.CommandRoomVisit(op,k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.CommandRoomVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.CommandRoomVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            var repeat=Op();
            var later=proof==null?null:proof with {Op=repeat.Id,Event=proof.Event+1};
            if(later!=null)ledger[repeat.Id]=later;
            trace=good with {Op=repeat.Id,Evidence=later};
            No(svc.CommandRoomVisit(repeat,k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
        }
    }
}
foreach(var path in paths)Replay(path);
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,failedRewards,guarded,stale,routes=paths.Length}));
