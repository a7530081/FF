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
Operation Op()=>new($"find-ew-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.FindEWPath[]>(File.ReadAllText("find-ew.json"))!;
int serial=0,crossStage=0;
void Replay(R.FindEWPath path,int answer){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.FindEWObservation? trace=null;
    R.FindEWReceipt? proof=null,previous=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"find-ew-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachFindEW((x,s)=>trace);
        svc.AttachFindEWReceipt((x,s)=>proof);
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
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?-1:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.FindEWObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,serial*100+i);
        var expected=new R.FindEWReceipt(k,stage,s.Actor,good.EventId,s.Scenes.Last(),menu,true,true,false,
            end || stage==0?null:1,end || stage==0?null:true,true,s.Actor.Area,s.Scenes.Length==2?s.Scenes[0]:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            void Reject(R.FindEWReceipt? bad){
                proof=bad;
                var result=svc.FindEWVisit(Op(),k,stage,v,menu,choice,true);
                No(result);
                Check(result.Reason=="missing-find-receipt","receipt gate");
            }
            Reject(null);
            Reject(expected with {Active=null});
            Reject(expected with {ArrivalArea=0});
            Reject(expected with {PriorScene=999});
            if(s.Actor.Npc is 1038744 or 1040003 or 1040009){
                int marker=s.Actor.Npc switch {1038744=>8912372,1040003=>8960244,_=>8960271};
                var fake=s.Actor with {Level=marker};
                trace=good with {Actor=fake};proof=expected with {Actor=fake};
                No(svc.FindEWVisit(Op(),k,stage,v with {Target=fake},menu,choice,true));
                trace=good;
            }
            foreach(var bad in new[]{expected with {Key=k with {Attempt=serial+1}},expected with {Stage=88},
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
                No(svc.FindEWVisit(Op(),k,stage,v with {Target=prior.Actor},menu,choice,true));
                trace=good;
            }
            proof=expected;
            previous=expected;
            No(svc.FindEWVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.FindEWVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.FindEWVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.FindEWVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=0};No(svc.FindEWVisit(Op(),k,stage,v,menu,0,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.FindEWVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.FindEWVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.FindEWVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.FindEWVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
        }
    }
}
foreach(var p in paths){
    Replay(p,0);
    if(p.Id==69958)Replay(p,1);

}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,crossStage,routes=paths.Length}));
