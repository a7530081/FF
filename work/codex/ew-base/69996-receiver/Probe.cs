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
Operation Op()=>new($"omega69996-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var path=JsonSerializer.Deserialize<R.Omega69996Route[]>(File.ReadAllText("omega69996.json"))!.Single();
int side=0,portals=0,snipe=0,serial=0;
int mode=0;
for(mode=0;mode<3;mode++)
for(int flags=0;flags<16;flags++)
for(int answer=1;answer<=3;answer++)Replay(flags,answer);
void Replay(int flags,int answer){
    for(int attempt=0;;attempt++){
        var prior=(checks,denied,paid,side,portals,snipe);
        try{SingleRun(flags,answer);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,side,portals,snipe)=prior;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(int flags,int answer){
    var k=new R.RouteKey("offline","10",69996,++serial);
    R.RouteLedger? host=null;
    R.Omega69996Observation? trace=null;
    R.Omega69996Stamp? ledger=null;
    R.OmegaReceipt? receipt=null;
    bool? content=(flags&8)!=0;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"omega69996-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachOmegaReceiver(x=>receipt);
        svc.AttachOmega69996((x,s)=>trace,(x,s)=>ledger,(x,id)=>x==k && id==30071?content:null);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),69995,90,flags);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255;
        host=new(k,stage,null,null,null);
        var op=Op();
        ledger=stage==4?new(k,stage,op.Id,serial,s.Actor):null;
        int[] film=stage==2?[flags>>3,flags&1,(flags>>1)&1]:[];
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.Omega69996Observation(k,stage,s.Actor,true,true,false,s.Scenes,film,end?null:0,end?null:false,
            stage is 0 or 255?null:1,stage is 2 or 4?true:null,ledger,stage==4?52:null,stage==4?"SNIPE_RESULT_SUCCESS":null,
            end?answer:null,end?true:null,end?true:null);
        using(var svc=Open()){
            void Reject(R.Omega69996Observation bad){
                Check(bad!=good || (stage==2 && content==null) || (stage==4 && ledger==null),"unchanged negative fixture");trace=bad;No(svc.Omega69996Visit(stage==4?op:Op(),k,stage,v,true));
            }
            trace=good;No(svc.Omega69996Visit(op,k,stage,v));
            foreach(var wrong in new[]{good with {Key=k with {Attempt=k.Attempt+1}},good with {Stage=99},
                good with {Actor=s.Actor with {Slot=99}},good with {Active=null},good with {Success=false},
                good with {Cancelled=true},good with {Flag=true},good with {AL=1},good with {AfterAL=0},
                good with {Answer=0},good with {Answer=4},good with {Reward=false},good with {Completed=false},good with {Scenes=[99]}})
                Reject(wrong);
            if(stage is 2 or 4)Reject(good with {Used=false});
            if(stage==2){
                for(int bit=0;bit<3;bit++)Reject(good with {Args=film.Select((x,j)=>j==bit?1-x:x).ToArray()});
                content=null;Reject(good);content=(flags&8)!=0;
            }
            if(stage==4){
                var ticket=ledger!;
                Reject(good with {Stamp=null});Reject(good with {Stamp=ticket with {Instance=serial+1}});
                Reject(good with {Stamp=ticket with {Key=k with {Attempt=999}}});
                Reject(good with {Result=null});Reject(good with {Result="FAILED"});Reject(good with {Snipe=53});
                Reject(good with {Scenes=[18]});ledger=null;Reject(good);ledger=ticket;
                snipe++;
            }
            if(stage==3 || end && mode!=0){
                var link=Op();
                R.SceneActor target=end?new(2012796,9064391,960,20):new(1040343,8961162,960,10);
                ledger=new(k,stage,link.Id,serial,target);
                int[] lines=end?[]:(flags&4)!=0?[65,66,67]:[70,71];
                var seen=new R.Omega69996Side(ledger,end?26:14,true,true,false,lines,end?true:null,end?329:null,end?true:null);
                Check(!svc.Omega69996SideSeen(link,k,stage,seen),"disabled side");
                foreach(var bad in new[]{seen with {Dispatched=false},seen with {Cancelled=true},seen with {Active=null},
                    seen with {Stamp=ledger with {Actor=s.Actor}},seen with {Scene=25},seen with {Stamp=ledger with {Instance=999}},
                    seen with {Lines=[0]},seen with {Answer=false},seen with {Used=false},seen with {Sound=0}})
                    Check(!svc.Omega69996SideSeen(link,k,stage,bad,true),"bad side");
                if(!end || mode==2){
                    Check(svc.Omega69996SideSeen(link,k,stage,seen,true),"side");
                    if(end)portals++;
                    side++;
                }else Check(!svc.Omega69996SideSeen(link,k,stage,seen with {Answer=false,Cancelled=true,Used=false},true),"portal declined");
                trace=good with {Actor=target,Scenes=[seen.Scene]};
                No(svc.Omega69996Visit(link,k,stage,v with {Target=target},true));
                ledger=null;
            }
            trace=good;
            if(end){
                var receiver=new R.Omega69996Stamp(k,255,op.Id,serial+2000,s.Actor);
                ledger=receiver;
                var value=new R.OmegaReceipt(receiver,8979212,receiver.Instance,7,7,true,true,true,25,answer,true,true);
                foreach(var bad in new R.OmegaReceipt?[]{null,value with {Stamp=receiver with {Actor=new(2012796,9064391,960,20)}},
                    value with {Stamp=receiver with {Event="old"}},value with {Range=9064400},value with {Source=serial},
                    value with {Current=8},value with {Inside=false},value with {Visible=null},value with {Interactive=false},
                    value with {Scene=26},value with {Answer=answer%3+1},value with {RewardEvent=null},value with {Completed=false}}){
                    receipt=bad;var deniedEnd=svc.Omega69996Visit(op,k,stage,v,true);
                    No(deniedEnd);Check(deniedEnd.Reason=="missing-receiver","receiver gate");
                }
                receipt=value;
                int reads=0;svc.AttachOmegaReceiver(x=>++reads==1?value:null);
                No(svc.Omega69996Visit(op,k,stage,v,true));svc.AttachOmegaReceiver(x=>receipt);
            }
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Level=9064400}},
                v with {Target=s.Actor with {Level=8979212}},v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Movies=[0]}}})
                No(svc.Omega69996Visit(op,k,stage,bad,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var result=svc.Omega69996Visit(op,k,stage,v,true);
            Check(result.Accepted && (end?result.Cleared && result.Reward?.Gil==1260:result.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {flags}/{stage} {result.Reason} next {result.Entry?.Seq}");
            if(end)paid++;
        }
        using(var svc=Open()){
            Check(svc.Omega69996Visit(op,k,stage,v,true).Accepted,"retry");
            No(svc.Omega69996Visit(Op(),k,stage,v,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?1260:0),"gil");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,retries,denied,paid,side,portals,snipe,routes=1}));
