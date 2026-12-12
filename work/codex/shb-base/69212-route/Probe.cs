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
Operation Op()=>new($"mineproofroute-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var path=JsonSerializer.Deserialize<R.MineRoute[]>(File.ReadAllText("mineproofroute.json"))!.Single();
int sites=0,trades=0;
for(int serial=0;serial<6;serial++){
    var k=new R.RouteKey("offline","10",69212,serial+1);
    R.RouteLedger? host=null;
    R.MineObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"mineproofroute-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachMineProof((x,s)=>trace);
        return svc;
    }
    bool alt=serial>=3;
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),69211,80,alt);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    var middle=path.Steps.Where(x=>x.Stage==3).ToList();
    int code=serial;
    for(int j=3;j>1;j--){
        int a=code%j;code/=j;
        (middle[a],middle[j-1])=(middle[j-1],middle[a]);
    }
    R.MineStep[] route=[..path.Steps.Take(3),..middle,..path.Steps.TakeLast(2)];
    for(int i=0;i<route.Length;i++){
        var s=route[i];
        int stage=s.Stage;
        bool end=stage==255;
        host=new(k,stage,null,null,null);
        int? answer=s.Menu==0?null:1+serial%(stage==0 && !alt?2:s.Menu);
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        int bit=s.Actor.Npc-2010808;
        R.MineSite? hit=stage==3?new(bit,true,i-3,i-2,bit switch {2=>"AL",3=>"BH",_=>null},bit==1?null:0,
            2002905,i-2,true,bit==1?new(11458,8136782,10,true,true,true):null):null;
        R.MineTrade? transfer=stage==4?new(1031732,2002905,3,3,0,1,true,false):null;
        var good=new R.MineObservation(k,stage,s.Actor,true,true,false,s.Scenes,answer,stage==0?alt:null,
            stage is 3 or 255?null:0,end?null:false,hit,transfer,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.MineObservation bad){
                trace=bad;No(svc.MineProofVisit(Op(),k,stage,v,bad.Answer,true));
            }
            trace=good;No(svc.MineProofVisit(Op(),k,stage,v,answer));
            foreach(var wrong in new[]{good with {Key=k with {Attempt=100}},good with {Stage=99},
                good with {Actor=s.Actor with {Slot=99}},good with {Active=null},good with {Success=false},
                good with {Cancelled=true},good with {Flag=true},good with {AL=1},good with {Answer=0},
                good with {Answer=s.Menu+1},good with {Reward=false},good with {Completed=false},good with {Scenes=[99]}})
                Reject(wrong);
            if(stage==0){
                Reject(good with {Alternate=!alt,Answer=1});
                Reject(good with {Alternate=null});
                if(!alt)Reject(good with {Answer=3});
            }
            if(hit!=null){
                Reject(good with {Site=null});
                foreach(var bad in new[]{hit with {Bit=0},hit with {BeforeAH=3},hit with {AfterAH=0},
                    hit with {AfterCH=0},hit with {Item=0},hit with {Granted=null},hit with {Used=false},
                    hit with {Before=1},hit with {Field="AH"}})Reject(good with {Site=bad});
                if(hit.Enemy is {} enemy){
                    Reject(good with {Site=hit with {Enemy=null}});
                    Reject(good with {Site=hit with {Field="AL",Before=0}});
                    foreach(var bad in new[]{enemy with {Base=1},enemy with {Level=0},enemy with {Slot=11},
                        enemy with {Assigned=null},enemy with {OwnerConfirmed=false},enemy with {Defeated=null}})
                        Reject(good with {Site=hit with {Enemy=bad}});
                }
                if(i>3)Reject(good with {Site=hit with {BeforeAH=0,AfterAH=1,AfterCH=1}});
            }
            if(transfer!=null){
                Reject(good with {Trade=null});
                foreach(var bad in new[]{transfer with {Receiver=1031734},transfer with {Item=1},transfer with {BeforeBH=2},
                    transfer with {Quantity=2},transfer with {Remaining=1},transfer with {Result=0},
                    transfer with {Transferred=null},transfer with {Cancelled=true}})Reject(good with {Trade=bad});
            }
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Level=8132210}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Movies=[0]}}})
                No(svc.MineProofVisit(Op(),k,stage,bad,answer,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var result=svc.MineProofVisit(op,k,stage,v,answer,true);
            Check(result.Accepted && (end?result.Cleared && result.Reward?.Gil==1407:result.Entry?.Seq==route[i+1].Stage),
                $"route {serial}/{i}/{stage} {result.Reason} next {result.Entry?.Seq}");
            if(end)paid++;
            if(stage==4)trades++;
            if(stage==3)sites++;
        }
        using(var svc=Open()){
            Check(svc.MineProofVisit(op,k,stage,v,answer,true).Accepted,"retry");
            No(svc.MineProofVisit(Op(),k,stage,v,answer,true));
            if(hit!=null && i<5){
                trace=good with {Site=hit with {BeforeAH=i-2,AfterAH=i-1,AfterCH=i-1}};
                No(svc.MineProofVisit(Op(),k,stage,v,answer,true));
            }
            Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?1407:0),"gil");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,sites,trades,routes=1}));
