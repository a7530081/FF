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
Operation Op()=>new($"handover68040route-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Handover68040RoutePath[]>(File.ReadAllText("handover68040route.json"))!;
int serial=0;
var orders=(from x in Enumerable.Range(2,5) from y in Enumerable.Range(2,5) from z in Enumerable.Range(2,5)
            where x!=y && y!=z && z!=x select (x,y,z)).ToArray();
Check(orders.Distinct().Count()==60,"orders");
int retries=0;
void Replay(R.Handover68040RoutePath path,int pick,int answer,int order,int missing=0){
    for(int attempt=0;;attempt++){
        var before=(checks,denied,paid);
        try{SingleRun(path,pick,answer,order,missing);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
                (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid)=before;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(R.Handover68040RoutePath path,int pick,int answer,int order,int missing){
    var a=path.Steps;
    var (x1,x2,x3)=orders[order];
    path=path with {Steps=[a[0],a[1],a[x1],a[x2],a[x3],a[7],a[8]]};
    int samples=3+order%8;
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Handover68040RouteObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"handover68040route-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachHandover68040Route((x,s)=>trace);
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
        bool obj=stage==2,end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        bool extra=s.Group==null;
        var g=s.Group;
        var kills=g?.Enemies;
        if(kills?.Length==2 && order%2!=0)kills=kills.Reverse().ToArray();
        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        int held=(order%4) switch {0=>1,1=>2,2=>5,_=>15};
        long transaction=serial+100L;
        var pre=new R.Handover68040Stock(transaction,R.Handover68040Phase.BeforeOffer,2002197,"BL",held);
        var post=pre with {Phase=R.Handover68040Phase.AfterCommit,Count=held-1};
        var receipt=new R.Handover68040Receipt(k,transaction,s.Actor,2002197,1,pre,post,1,true,false);
        R.Handover68040Proof? proof=stage switch {
            1=>new(null,null,2002199,"BH",null,null,null,null,null,null,null,null,null,null,null),
            2=>new(g!.Slots[order%2],order%3==0?s.Actor.Npc:g.Enemies[order%g.Limit].Level,2002199,"DL",
                2002196,"DH",count==2?samples:count+1,count+1,"AH",true,null,null,null,null,null),
            3=>new(null,null,null,null,2002196,"BH",samples,null,null,null,Math.Min(9,samples),2002197,"BL",0,null),
            255=>new(null,null,null,null,2002196,"BH",samples,null,null,null,null,2002197,"BL",null,receipt),
            _=>null};
        var good=new R.Handover68040RouteObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            g!=null?true:null,g?.Bit,g?.Field,g?.Limit,kills,kills?.Length>0?true:null,extra?true:null,proof);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.Handover68040RouteObservation bad){
                trace=bad;
                No(svc.Handover68040RouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(proof!=null){
                Reject(good with {Proof=null});
                Reject(good with {Proof=proof with {SampleCount=null,SampleField="AL"}});
                if(!end)Reject(good with {Proof=proof with {Trade=receipt}});
                if(stage==2){
                    Reject(good with {Proof=proof with {Slot=0}});
                    Reject(good with {Proof=proof with {Target=a.First(x=>x.Group!=null && x.Actor!=s.Actor).Group!.Enemies[0].Level}});
                    Reject(good with {Proof=proof with {Bait=2002196}});
                    Reject(good with {Proof=proof with {TotalField="AL"}});
                    Reject(good with {Proof=proof with {ConfirmedCredit=false}});
                    Reject(good with {Proof=proof with {TotalAfter=count}});
                }else if(stage==3){
                    Reject(good with {Proof=proof with {Branch=proof.Branch+1}});
                    Reject(good with {Proof=proof with {PackageCount=null}});
                }else if(end){
                    Reject(good with {Proof=proof with {Package=2002196}});
                    Reject(good with {Proof=proof with {PackageCount=0}});
                    Reject(good with {Proof=proof with {Trade=null}});
                    void RejectTrade(R.Handover68040Receipt badTrade)=>Reject(good with {Proof=proof with {Trade=badTrade}});
                    RejectTrade(receipt with {Key=k with {Attempt=serial+1}});
                    RejectTrade(receipt with {Transaction=transaction+1});
                    RejectTrade(receipt with {Recipient=a[7].Actor});
                    RejectTrade(receipt with {OfferedItem=2002196});
                    RejectTrade(receipt with {Quantity=2});
                    RejectTrade(receipt with {Before=null});
                    RejectTrade(receipt with {After=null});
                    RejectTrade(receipt with {Before=post,After=pre});
                    RejectTrade(receipt with {Before=pre with {Phase=R.Handover68040Phase.AfterCommit}});
                    RejectTrade(receipt with {After=post with {Phase=R.Handover68040Phase.BeforeOffer}});
                    RejectTrade(receipt with {Before=pre with {Count=0}});
                    RejectTrade(receipt with {After=post with {Count=held}});
                    RejectTrade(receipt with {After=post with {Count=held-2}});
                    RejectTrade(receipt with {After=post with {Item=2002196}});
                    RejectTrade(receipt with {Before=pre with {Field="BH"}});
                    RejectTrade(receipt with {After=post with {Transaction=transaction+1}});
                    RejectTrade(receipt with {Cancelled=true});
                    RejectTrade(receipt with {TradeResult=0});
                    RejectTrade(receipt with {Committed=false});
                }
            }
            if(extra){
                Reject(good with {ActiveNpc=null});Reject(good with {ActiveNpc=false});
                var marker=s.Actor with {Level=0};
                trace=good with {Actor=marker};
                No(svc.Handover68040RouteVisit(Op(),k,stage,v with {Target=marker},menu,choice,true));
            }else Reject(good with {ActiveNpc=true});
            if(g!=null){
                var other=a.First(x=>x.Group!=null && x.Actor!=s.Actor);
                Reject(good with {Defeated=[other.Group!.Enemies[0],..kills!.Skip(1)]});
                Reject(good with {ConfirmedGroup=null});Reject(good with {Bit=g.Bit+1});
                Reject(good with {Field="ZZ"});Reject(good with {FinalCount=g.Limit-1});
                Reject(good with {Defeated=null});
                if(kills!.Length>0){
                    Reject(good with {AllDead=false});
                    Reject(good with {Defeated=kills.Skip(1).ToArray()});
                    Reject(good with {Defeated=[kills[0],..kills.Skip(2),kills[0]]});
                    Reject(good with {Defeated=[kills[0] with {Slot=0},..kills.Skip(1)]});
                    Reject(good with {Defeated=[kills[0] with {Level=0},..kills.Skip(1)]});
                }else Reject(good with {Defeated=[new(1,2,3)]});
            }else Reject(good with {ConfirmedGroup=true});
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.Handover68040RouteVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Handover68040RouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=6};No(svc.Handover68040RouteVisit(Op(),k,stage,v,6,choice,true));
            trace=good with {Answer=0};No(svc.Handover68040RouteVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.Handover68040RouteVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Handover68040RouteVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.Handover68040RouteVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.Handover68040RouteVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.Handover68040RouteVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && !end && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1,Proof=proof! with {TotalAfter=count+2}};
                No(svc.Handover68040RouteVisit(Op(),k,stage,v,menu,choice,true));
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
    for(int order=0;order<60;order++)Replay(p,order%5,0,order);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,retries,routes=paths.Length}));
