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
Operation Op()=>new($"look69185-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var path=JsonSerializer.Deserialize<R.Look69185Route[]>(File.ReadAllText("look69185.json"))!.Single();
int views=0,credits=0,cancelled=0,serial=0;
int[][] patterns=[[],[7],[8],[7,8],[8,7]];
int[] runs=new int[patterns.Length];
for(int mode=0;mode<patterns.Length;mode++)
for(int slot=2;slot<=3;slot++)
for(int order=0;order<2;order++)
for(int answer=1;answer<=3;answer++){Replay(slot,order,answer,mode);runs[mode]++;}
void Replay(int slot,int order,int answer,int mode){
    for(int attempt=0;;attempt++){
        var prior=(checks,denied,paid,views,credits,cancelled);
        try{SingleRun(slot,order,answer,mode);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,views,credits,cancelled)=prior;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(int slot,int order,int answer,int mode){
    var k=new R.RouteKey("offline","10",69185,++serial);
    R.RouteLedger? host=null;
    R.Look69185Observation? trace=null;
    R.Look69185Ticket? ledger=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"look69185-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachLook69185((x,s)=>trace,(x,s)=>ledger);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),69184,79);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    var route=path.Steps.Where(x=>x.Stage!=2 || x.Actor.Slot==1 || x.Actor.Slot==slot).ToArray();
    if(order==1)(route[2],route[3])=(route[3],route[2]);
    int al=0,bh=0;
    for(int i=0;i<route.Length;i++){
        var s=route[i];
        int stage=s.Stage;
        bool end=stage==255,watch=s.Actor.Npc==2010141;
        host=new(k,stage,null,null,null);
        var op=Op();
        var live=new R.Look69185Ticket(k,stage,s.Actor.Npc,s.Actor.Level,818,s.Actor.Slot,100*serial+i,op.Id);
        ledger=live;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),[],s.Made,[]),null,true,true,true,false);
        R.Look69185Credit? hit=stage!=2?null:watch?
            new(1,false,al,bh,1,bh,36,"SNIPE_RESULT_SUCCESS",null,null,null,null,null,true):
            new(2,false,al,bh,al,1,null,null,2002673,"BL",1,true,true,true);
        var good=new R.Look69185Observation(live,true,true,false,s.Scenes,stage is 2 or 4?true:null,hit,
            stage==3?answer:null,stage==4?50:null,stage==4?731:null,stage==4?true:null,
            stage is 1 or 3 or 4?1:null,end?true:null,end?true:null);
        using(var svc=Open()){
            void Reject(R.Look69185Observation bad){
                trace=bad;No(svc.Look69185Visit(op,k,stage,v,true));
            }
            trace=good;No(svc.Look69185Visit(op,k,stage,v));
            foreach(var wrong in new[]{good with {Active=null},good with {Success=false},good with {Cancelled=true},
                good with {Answer=0},good with {Answer=4},good with {AfterAL=0},
                good with {Reward=false},good with {Completed=false},good with {Scenes=[99]}})
                Reject(wrong);
            Reject(good with {Ticket=live with {Dispatch=live.Dispatch+1}});
            ledger=null;Reject(good);ledger=live;
            foreach(var stale in new[]{live with {Key=k with {Attempt=999}},live with {Dispatch=0},live with {Stage=99},
                live with {Slot=99},live with {Level=0},live with {Event="old"}}){
                ledger=stale;Reject(good with {Ticket=stale});
            }
            ledger=live;
            if(stage is 2 or 4)Reject(good with {Used=false});
            if(hit!=null){
                Reject(good with {Credit=null});
                foreach(var bad in new[]{hit with {AfterFlag=null},hit with {AfterFlag=false},hit with {Bit=0},hit with {Flag=true},hit with {AfterAL=2},hit with {AfterBH=2}})
                    Reject(good with {Credit=bad});
                if(watch){
                    Reject(good with {Credit=hit with {Result="FAILED"}});
                    Reject(good with {Credit=hit with {Snipe=35}});
                    Reject(good with {Credit=hit with {Item=2002673}});
                    var fail=Op();
                    ledger=live with {Event=fail.Id,Dispatch=live.Dispatch+50};
                    trace=good with {Ticket=ledger,Success=false,Cancelled=true,Credit=hit with {AfterAL=0,Result="FAILED"}};
                    No(svc.Look69185Visit(fail,k,stage,v,true));cancelled++;
                    ledger=live;
                }else{
                    foreach(var bad in new[]{hit with {BeforeBH=1,Flag=false},hit with {Item=2002674},hit with {Held=0},hit with {Field="BH"},
                        hit with {Inventory=null},hit with {Applied=false}})Reject(good with {Credit=bad});
                    int other=5-slot;
                    trace=good with {Ticket=live with {Slot=other}};
                    No(svc.Look69185Visit(op,k,stage,v with {Target=s.Actor with {Slot=other}},true));
                }
                if(i==3){
                    var earlier=Op();
                    ledger=live with {Event=earlier.Id};
                    trace=good with {Ticket=ledger,Credit=hit with {BeforeAL=0,BeforeBH=0,AfterAL=watch?1:0,AfterBH=watch?0:1}};
                    No(svc.Look69185Visit(earlier,k,stage,v,true));ledger=live;
                }
            }
            if(stage==4){
                Reject(good with {Picture=730});Reject(good with {Action=49});Reject(good with {Looked=null});
                foreach(int viewSlot in patterns[mode]){
                    var show=Op();
                    var stamp=new R.Look69185Ticket(k,4,5010000,null,818,viewSlot,1000*serial+viewSlot,show.Id);
                    ledger=stamp;
                    var view=new R.Look69185View(stamp,11,2002674,"BH",1,731,"EVENT_STATE_MOUNT_NORMAL",true,false);
                    Check(!svc.Look69185Viewed(show,k,view),"disabled view");
                    foreach(var wrong in new[]{view with {Shown=false},view with {Cancelled=true},view with {Count=0},
                        view with {Picture=1},view with {Field="BL"},view with {Scene=10},view with {Item=2002673},
                        view with {Ticket=stamp with {Slot=15-viewSlot}}})
                        Check(!svc.Look69185Viewed(show,k,wrong,true),"wrong view");
                    Check(svc.Look69185Viewed(show,k,view,true),"view");views++;
                    trace=good with {Ticket=stamp,Scenes=[11]};
                    No(svc.Look69185Visit(show,k,stage,v,true));
                    ledger=live;
                }
            }
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Level=0}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Movies=[0]}}})
                No(svc.Look69185Visit(op,k,stage,bad,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var result=svc.Look69185Visit(op,k,stage,v,true);
            Check(result.Accepted && (end?result.Cleared && result.Reward?.Gil==968:result.Entry?.Seq==route[i+1].Stage),
                $"route {serial}/{stage} {result.Reason} next {result.Entry?.Seq}");
            if(end)paid++;
            if(hit!=null){al=hit.AfterAL;bh=hit.AfterBH;credits++;}
        }
        using(var svc=Open()){
            Check(svc.Look69185Visit(op,k,stage,v,true).Accepted,"retry");
            var again=Op();
            ledger=live with {Event=again.Id,Dispatch=live.Dispatch+500};
            trace=good with {Ticket=ledger};
            No(svc.Look69185Visit(again,k,stage,v,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?968:0),"gil");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,retries,denied,paid,views,credits,cancelled,routes=1,runs}));
