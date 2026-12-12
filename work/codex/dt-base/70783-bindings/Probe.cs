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
Operation Op()=>new($"key70783-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Key70783Path[]>(File.ReadAllText("key70783.json"))!;
int serial=0;
void Replay(R.Key70783Path path,int reportedBH){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Key70783Observation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"key70783-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachKey70783((x,s)=>trace);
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
        bool end=stage==255;
        host=new(k,stage,null,null,null);
        int? choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        R.Key70783Work? work=stage switch {
            0=>null,1=>new(1,null,null,null,null,null,null,null),
            2=>new(null,1,2003709,1,null,20,20,true),
            3=>new(1,null,2003709,null,1,null,null,null),
            _=>new(null,null,2003709,null,reportedBH,null,null,null)
        };
        var good=new R.Key70783Observation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            end?null:stage==2?3:0,stage==2?0:null,end?null:false,end?true:null,end?true:null,work);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.Key70783Observation? observation){
                trace=observation;
                No(svc.Key70783Visit(Op(),k,stage,v,choice,true));
            }
            Reject(null);
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Flag1=true},good with {Reward=false},good with {Completed=false}})
                Reject(bad);
            if(stage!=2)Reject(good with {AL=3});
            if(work!=null){
                Reject(good with {Work=null});
                Reject(good with {Work=work with {Item=2003710}});
                Reject(good with {Work=work with {ResultAL=2}});
                if(stage==2){
                    Reject(good with {BL=null,AL=0});
                    Reject(good with {BL=1,AL=0});
                    foreach(var bad in new[]{work with {ResultAH=0},work with {CH=null},work with {CH=0},
                        work with {CH=null,BH=1},work with {ProgressScene=null},work with {SyncScene=null},
                        work with {SyncedAfterProgress=null},work with {SyncedAfterProgress=false},
                        work with {ProgressScene=null,SyncScene=22},work with {ProgressScene=null,SyncScene=24}})
                        Reject(good with {Work=bad});
                    foreach(var (actor,level,slot,scene) in new[]{(2014474,11041635,17,22),(2014475,11041636,18,24)}){
                        var wrong=s.Actor with {Npc=actor,Level=level,Slot=slot};
                        trace=good with {Actor=wrong,Scenes=[scene-1,scene]};
                        No(svc.Key70783Visit(Op(),k,stage,v with {Target=wrong},choice,true));
                    }
                }
                if(stage>=3){
                    Reject(good with {Work=work with {BH=null}});
                    Reject(good with {Work=work with {BH=16}});
                    if(stage==3)Reject(good with {Work=work with {BH=0}});
                }
            }
            trace=good;
            No(svc.Key70783Visit(Op(),k,stage,v,choice));
            No(svc.Key70783Visit(Op(),k,stage,v,0,true));
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}}})
                No(svc.Key70783Visit(Op(),k,stage,bad,choice,true));
            for(int j=0;j<s.Bound.Length;j++){
                var cast=s.Bound.ToArray();
                cast[j]=cast[j] with {Slot=stage==3?22:77};
                No(svc.Key70783Visit(Op(),k,stage,v with {Cast=v.Cast with {Bound=cast}},choice,true));
            }
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.Key70783Visit(op,k,stage,v,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;

        }
        using(var svc=Open()){
            Check(svc.Key70783Visit(op,k,stage,v,choice,true).Accepted,"retry");
            No(svc.Key70783Visit(Op(),k,stage,v,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
        }
    }
}
Replay(paths.Single(),0);
Replay(paths.Single(),1);
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid}));
