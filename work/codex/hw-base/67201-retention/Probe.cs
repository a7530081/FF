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
int retries=0;
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"travel67201-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Travel67201Path[]>(File.ReadAllText("travel67201.json"))!;
int serial=0,travel=0,alternate=0;
void Replay(R.Travel67201Path path,int pick,int answer){
    for(int attempt=0;;attempt++){
        var prior=(checks,denied,paid,travel,alternate);
        try{SingleRun(path,pick,answer);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,travel,alternate)=prior;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(R.Travel67201Path path,int pick,int answer){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Travel67201Observation? trace=null;
    R.Travel67201Activation? active=null;
    R.Travel67201Transfer? move=null;
    R.Travel67201Arrival? arrival=null;
    R.TravelLink[] trail=[];
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"travel67201-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachStrictTravel(true);
        svc.AttachTravel67201((x,s)=>trace);
        svc.AttachTravel67201Activation((x,s)=>active);
        svc.AttachTravel67201Transfer((x,s)=>move);
        svc.AttachTravel67201Arrival((x,s)=>arrival);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=s.Kind=="interact-eobj",end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.Travel67201Observation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj || (path.Id==67201 && stage==2)?true:null,
            stage is 2 or 3?serial*100+stage:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.Travel67201Observation bad){
                trace=bad;
                No(svc.Travel67201Visit(Op(),k,stage,v,menu,choice,true,trail));
            }
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(stage==2){
                var enabled=new R.Travel67201Activation(k,stage,serial*100+stage,s.Actor,true,true);
                foreach(var invalid in new R.Travel67201Activation?[]{null,enabled with {Stage=3},
                    enabled with {Actor=s.Actor with {Slot=20}},enabled with {Actor=s.Actor with {Level=5934975}},
                    enabled with {EventId=1},enabled with {Key=k with {Attempt=99}},enabled with {Present=false},enabled with {Enabled=null}}){
                    active=invalid;
                    Reject(good);
                }
                active=enabled;
            }
            if(stage==3){
                long id=serial*100+stage;
                long transfer=5000+serial;
                // One candidate point and two distinct synthetic destinations, with no radius assumptions.
                var target=pick switch {
                    0=>new R.Travel67201Point(402,214.306,-65.706,-615.842),
                    1=>new R.Travel67201Point(402,227,-71,-617),
                    _=>new R.Travel67201Point(402,234,-72,-619)
                };
                var dispatched=new R.Travel67201Transfer(k,stage,id,s.Actor,transfer,22,1037,true,true,false,target);
                var landed=new R.Travel67201Arrival(k,stage,id,s.Actor,transfer,true,true,false,target);
                arrival=landed;
                foreach(var invalid in new R.Travel67201Transfer?[]{null,dispatched with {Key=k with {Attempt=99}},
                    dispatched with {EventId=id-1},dispatched with {Scene=15},dispatched with {Film=1019},
                    dispatched with {TransferId=0},dispatched with {Triggered=null},dispatched with {Moved=false},
                    dispatched with {Cancelled=true},dispatched with {Source=path.Steps[2].Actor}}){
                    move=invalid;
                    Reject(good);
                }
                move=dispatched;
                foreach(var invalid in new R.Travel67201Arrival?[]{null,landed with {EventId=id-1},landed with {Stage=2},
                    landed with {Confirmed=false},landed with {AfterMove=null},landed with {Cancelled=true},
                    landed with {Key=k with {Attempt=99}},landed with {Source=s.Actor with {Slot=20}},
                    landed with {TransferId=transfer-1},landed with {Actual=target with {X=target.X+1}},
                    landed with {Actual=target with {Y=target.Y+1}},landed with {Actual=target with {Z=target.Z+1}}}){
                    arrival=invalid;
                    Reject(good);
                }
                foreach(var invalid in new[]{target with {Area=401},target with {X=double.NaN},target with {Z=double.PositiveInfinity}}){
                    move=dispatched with {Destination=invalid};arrival=landed with {Actual=invalid};
                    Reject(good);
                }
                move=dispatched;arrival=landed;
                Reject(good with {EventId=id+1});
            }
            trace=good;
            No(svc.Travel67201Visit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Travel67201Visit(Op(),k,stage,v,menu,choice,true,trail));
            }
            trace=good with {Answer=5};No(svc.Travel67201Visit(Op(),k,stage,v,5,choice,true,trail));
            trace=good with {Answer=0};No(svc.Travel67201Visit(Op(),k,stage,v,0,choice,true,trail));
            trace=good with {Choice=path.Options.Length};No(svc.Travel67201Visit(Op(),k,stage,v,menu,path.Options.Length,true,trail));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Travel67201Visit(Op(),k,stage,bad,menu,choice,true,trail));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            if(stage==0)No(svc.QuestAccept(Op(),k.Quest,s.Actor.Npc));
            if(stage is 1 or 2)No(svc.QuestTalk(Op(),k.Quest,s.Actor.Npc));
            if(stage==3)No(svc.QuestInteract(Op(),k.Quest,s.Actor.Npc,s.Actor.Level));
            if(end)No(svc.QuestComplete(Op(),k.Quest,s.Actor.Npc,pick));
            if(stage>0){
                void Broken(R.TravelLink[] bad){
                    var res=svc.Travel67201Visit(Op(),k,stage,v,menu,choice,true,bad);
                    No(res);Check(res.Reason=="missing-travel-record","receipt "+res.Reason);
                }
                Broken([..trail[..^1],trail[^1] with {Id="unknown"}]);
                Broken([trail[0] with {Trace=trail[0].Trace with {Success=false}},..trail[1..]]);
                if(end){
                    for(int j=0;j<10;j++)Broken([..trail[..^1],trail[^1] with {Id="other-"+j}]);
                    var last=trail[^1];
                    var dest=last.Move!.Destination with {X=last.Move.Destination.X+1};
                    Broken([..trail[..^1],last with {Move=last.Move with {Destination=dest},Arrival=last.Arrival! with {Actual=dest}}]);
                    Broken([..trail[..2],trail[2] with {Active=trail[2].Active! with {EventId=1}},last]);
                    No(svc.Travel67201Visit(Op(),k,stage,v,menu,choice,true,[..trail[..^1],last with {Trace=last.Trace with {Key=k with {Attempt=999}}}]));
                }
            }
            var ok=svc.Travel67201Visit(op,k,stage,v,menu,choice,true,trail);
            if(end && File.Exists("control.txt")){
                No(ok);Check(ok.Reason=="missing-travel-record" && svc.GetInventorySnapshot(Op()).Gil==balance,"control");
                return;
            }
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;
            if(obj){travel++;if(pick!=0)alternate++;}


        }
        using(var svc=Open()){
            Check(svc.Travel67201Visit(op,k,stage,v,menu,choice,true,trail).Accepted,"retry");
            No(svc.Travel67201Visit(Op(),k,stage,v,menu,choice,true,trail));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.Travel67201Visit(Op(),k,stage,v,menu,choice,true,trail));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?1:0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
        trail=[..trail,new(op.Id,v,good,stage==2?active:null,stage==3?move:null,stage==3?arrival:null)];
    }
}
{
    var sample=paths.Single();
    using var plain=new R(jobs,Path.GetFullPath("default.json"));
    plain.AttachItems(items,starter);plain.AttachQuests(book);
    plain.CreateCharacter(Op(),"GLA");
    plain.BeforeContactChain(Op(),sample.Prior,sample.Level);
    var claim=Op();
    Check(plain.QuestAccept(claim,67201,sample.Steps[0].Actor.Npc).Entry?.Seq==1,"default accept");
    Check(plain.QuestAccept(claim,67201,sample.Steps[0].Actor.Npc).Entry?.Seq==1,"default retry");
    Check(plain.QuestTalk(Op(),67201,sample.Steps[1].Actor.Npc).Entry?.Seq==2,"default talk");
    Check(plain.QuestTalk(Op(),67201,sample.Steps[2].Actor.Npc).Entry?.Seq==3,"default second talk");
}
for(int answer=0;answer<3;answer++)
    for(int pick=0;pick<3;pick++)Replay(paths.Single(),pick,answer);
Console.WriteLine(JsonSerializer.Serialize(new{checks,retries,denied,paid,travel,alternate,routes=paths.Length}));
