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
Operation Op()=>new($"passproofroute-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.PassProofRoutePath[]>(File.ReadAllText("passproofroute.json"))!;
int serial=0;
int retries=0,receiptRejects=0;
void Replay(R.PassProofRoutePath path,int pick,int answer,int order,int missing=0){
    for(int attempt=0;;attempt++){
        var before=(checks,denied,paid,receiptRejects);
        try{SingleRun(path,pick,answer,order,missing);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
                (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,receiptRejects)=before;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(R.PassProofRoutePath path,int pick,int answer,int order,int missing){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.PassProofRouteObservation? trace=null;
    R.PassProofCheckpoint? current=null;
    R.PassProofWin? victory=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"passproofroute-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachPassProofRoute((x,s)=>trace);
        svc.AttachPassProofLedger(x=>x==k?current:null);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior.Where(x=>x!=missing).ToArray(),path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=(s.Kind=="interact-eobj"),end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        bool extra=!obj;
        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var op=Op();
        if(stage==4)victory=new(k,10000L+serial,op.Id);
        current=stage switch {4=>new(victory!,null),255=>new(victory!,op.Id),_=>null};
        Operation TestOp()=>stage is 4 or 255?op:Op();
        var good=new R.PassProofRouteObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            extra?true:null,stage is 4 or 255?109:null,stage is 4 or 255?458:null,
            stage==4?"DIRECTOR_RESULT_ID_QUEST_BATTLE_1":null,stage==4?true:null,stage==255?418:null,stage==255?true:null,current);

        using(var svc=Open()){
            void Reject(R.PassProofRouteObservation bad){
                trace=bad;
                No(svc.PassProofRouteVisit(TestOp(),k,stage,v,menu,choice,true));
            }
            if(stage is 4 or 255){
                var active=current!;
                var old=active with {Win=active.Win with {Instance=active.Win.Instance-1}};
                int start=denied;
                Reject(good with {Proof=null});
                Reject(good with {Proof=old});
                Reject(good with {Proof=active with {Win=active.Win with {VictoryId="prior-win"}}});
                current=null;Reject(good);current=active;
                var staleOp=Op();
                trace=good with {Proof=stage==4?old with {Win=old.Win with {VictoryId=staleOp.Id}}:
                    old with {ReturnId=staleOp.Id}};
                No(svc.PassProofRouteVisit(staleOp,k,stage,v,menu,choice,true));
                if(stage==255){
                    Reject(good with {Proof=active with {ReturnId="prior-return"}});
                    // Even concordant event + ledger cannot replace the persisted victory.
                    current=old;Reject(good with {Proof=current});
                    current=active with {Win=active.Win with {VictoryId="missing-win"}};
                    Reject(good with {Proof=current});
                    current=active;
                }
                receiptRejects+=denied-start;
                Reject(good with {Battle=158});Reject(good with {BattleArea=418});
                if(stage==4){
                    Reject(good with {Won=false});Reject(good with {Won=null});Reject(good with {Director=null});
                    Reject(good with {Director="DIRECTOR_RESULT_ID_QUEST_BATTLE_2"});Reject(good with {ReturnArea=418});
                }else{
                    Reject(good with {ReturnArea=458});Reject(good with {TerritoryEvent=false});Reject(good with {Won=true});
                }
            }else Reject(good with {Battle=109});
            if(extra){
                Reject(good with {ActiveNpc=null});Reject(good with {ActiveNpc=false});
                var marker=s.Actor with {Level=5865255};
                trace=good with {Actor=marker};
                No(svc.PassProofRouteVisit(TestOp(),k,stage,v with {Target=marker},menu,choice,true));
            }else Reject(good with {ActiveNpc=true});
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.PassProofRouteVisit(TestOp(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.PassProofRouteVisit(TestOp(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=6};No(svc.PassProofRouteVisit(TestOp(),k,stage,v,6,choice,true));
            trace=good with {Answer=0};No(svc.PassProofRouteVisit(TestOp(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.PassProofRouteVisit(TestOp(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=stage==255?5865255:0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.PassProofRouteVisit(TestOp(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.PassProofRouteVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            if(stage is 4 or 255){
                var active=current!;
                current=active with {Win=active.Win with {Instance=active.Win.Instance+1}};
                No(svc.PassProofRouteVisit(op,k,stage,v,menu,choice,true));
                receiptRejects++;
                current=active;
            }
            Check(svc.PassProofRouteVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.PassProofRouteVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && !end && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.PassProofRouteVisit(Op(),k,stage,v,menu,choice,true));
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
    }
}
foreach(var p in paths){
    Replay(p,-1,0,0,p.Prior.Single());
    for(int order=0;order<1;order++)
      for(int a=0;a<p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,a,order);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,a,order);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,retries,receiptRejects,routes=paths.Length}));
