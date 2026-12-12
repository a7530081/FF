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
Operation Op()=>new($"inquiry67532-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var path=JsonSerializer.Deserialize<R.Inquiry67532Route[]>(File.ReadAllText("inquiry67532.json"))!.Single();
int cancelled=0,inquiries=0,serial=0;
foreach(int[] mistakes in new int[][]{[],[2],[3],[2,3]}){
    var k=new R.RouteKey("offline","10",67532,++serial);
    R.RouteLedger? host=null;
    R.Inquiry67532Observation? trace=null;
    R.Inquiry67532Session? current=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"inquiry67532-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachInquiry67532((x,s)=>trace,x=>current);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),67531,56);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool talk=stage==1,end=stage==255;
        host=new(k,stage,null,null,null);
        var op=Op();
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),[],[],[]),null,true,true,true,false);
        int? answer=talk?1:null;
        current=talk?new(k,s.Actor,serial,op.Id,"QST_HeaVna402",true):null;
        var good=new R.Inquiry67532Observation(k,stage,s.Actor,true,true,false,s.Scenes,answer,talk?0:null,talk?1:null,
            talk?true:null,talk?true:null,current,end?true:null,end?true:null);
        using(var svc=Open()){
            void Reject(R.Inquiry67532Observation bad){
                trace=bad;No(svc.Inquiry67532Visit(op,k,stage,v,bad.Answer,true));
            }
            trace=good;No(svc.Inquiry67532Visit(op,k,stage,v,answer));
            foreach(var wrong in new[]{good with {Key=k with {Attempt=99}},good with {Stage=99},
                good with {Actor=s.Actor with {Slot=99}},good with {Active=null},good with {Success=false},
                good with {Cancelled=true},good with {Answer=0},good with {Answer=4},good with {BeforeAL=1},
                good with {AfterAL=0},good with {Reward=false},good with {Completed=false},good with {Scenes=[99]}})
                Reject(wrong);
            if(talk){
                var live=current!;
                foreach(int wrong in mistakes){
                    var fail=Op();
                    current=live with {Event=fail.Id};
                    trace=good with {Session=current,Answer=wrong,Cancelled=true,Success=false,AfterAL=0,WalkOut=false,FadeOut=false};
                    var result=svc.Inquiry67532Visit(fail,k,stage,v,wrong,true);
                    No(result);Check(result.Reason=="cancelled-answer","wrong cancellation");cancelled++;
                }
                current=live;
                Reject(good with {Session=null});Reject(good with {Answer=null});
                Reject(good with {Answer=2});Reject(good with {Answer=3});
                Reject(good with {WalkOut=false});Reject(good with {FadeOut=null});
                Reject(good with {Session=live with {Instance=serial+1}});
                current=null;Reject(good);
                foreach(var bad in new[]{live with {Layer="QST_HeaVna409"},live with {Active=null},
                    live with {Instance=0},live with {Actor=s.Actor with {Level=5935449}},
                    live with {Key=k with {Attempt=99}},live with {Event="stale"}}){
                    current=bad;Reject(good with {Session=bad});
                }
                current=live;
            }
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Level=5935449}},
                v with {Target=s.Actor with {Area=419}},v with {Cast=v.Cast with {Created=[1]}}})
                No(svc.Inquiry67532Visit(op,k,stage,bad,answer,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.Inquiry67532Visit(op,k,stage,v,answer,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==496:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {serial}/{stage} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;
            if(talk)inquiries++;
        }
        using(var svc=Open()){
            Check(svc.Inquiry67532Visit(op,k,stage,v,answer,true).Accepted,"retry");
            if(talk){
                current=current! with {Instance=serial+1};
                No(svc.Inquiry67532Visit(op,k,stage,v,answer,true));
                var again=Op();
                current=current with {Event=again.Id};trace=good with {Session=current};
                No(svc.Inquiry67532Visit(again,k,stage,v,answer,true));
            }else No(svc.Inquiry67532Visit(Op(),k,stage,v,answer,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?496:0),"gil");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,cancelled,inquiries,routes=1}));
