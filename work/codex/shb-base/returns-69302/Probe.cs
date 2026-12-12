#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"shared-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
int retries=0;
InventorySnapshot Snapshot(R r){var op=Op();return Retry(()=>r.GetInventorySnapshot(op));}
T Retry<T>(Func<T> f){
    for(int i=0;;i++)try{return f();}catch(IOException ex) when(i<5 && (ex.HResult&65535) is 1175 or 32 or 33){retries++;Thread.Sleep(75*(i+1));}
}
var plans=JsonSerializer.Deserialize<ReturnVisitPlan[]>(File.ReadAllBytes("returnvisit.json"))!;
int high=0;
const int first=69302;
for(int run=0;run<21;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"returnvisit-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachReturnVisit(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<10?69301:run<13?69317:69544,80);return true;});
        int[] ids=run<10?[69328]:run<13?[]:[67248,68693,69372];
        int mask=run<10?run%2:run-13;
        for(int i=0;i<ids.Length;i++)if((mask&(1<<i))!=0){
            var add=Op();Retry(()=>{r.SeedStoryTest(add,ids[i]);return true;});
        }
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>t.Id==(run<10?69302:run<13?69318:69545))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.ReturnVisitRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run/2;
        int Qty(R r)=>pick<0?0:Snapshot(r).Slots.Where(x=>x.ItemId==p.Items[pick].Id && !x.Hq).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.ReturnReceipt V(R.ReturnVisitRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.ReturnReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitReturnVisit(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.ReturnReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==69302)claim=claim with {Films="2242",First=run%2==1};
        if(p.Id==69545)claim=claim with {Trade=33,Item=2003057,Qty=1,Films="2428,2429",First=((run-13)&2)!=0,Second=((run-13)&4)!=0};
        void Step(R.ReturnReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitReturnVisit(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.First!=null)Reject(r,e with {First=!e.First});
            if(e.Arrived!=null){Reject(r,e with {Arrived=false});Reject(r,e with {Films="2334,2336,2335,2337,2338"});}
            if(e.Prompt!=null)Reject(r,e with {Prompt=13});
            if(e.Agreed!=null)Reject(r,e with {Agreed=false});
            if(e.Films!=null)Reject(r,e with {Films=null});
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=2});}
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var x in rows.Where(x=>x.Stage!=255)){
            var e=V(x);
            e=(p.Id,x.Stage) switch{
                (69302,2)=>e with {Item=2002970,Qty=1},
                (69302,3)=>e with {Item=2002970,Qty=1,Trade=15,Films="2241"},
                (69318,1)=>e with {Agreed=true,Prompt=run==10?10:run==11?20:24},
                (69318,2)=>e with {Arrived=true,Agreed=true,Films="2334,2335,2336,2337,2338"},
                (69545,2)=>e with {Films="2427"},
                (69545,3)=>e with {Item=2003057,Qty=1},
                (69545,4)=>e with {Trade=25,Item=2003057,Qty=1,First=((run-13)&1)!=0},
                _=>e
            };
            Step(e,rows.First(y=>y.Stage>x.Stage).Stage);
        }
        using(var r=Open()){
            if(claim.First!=null)Reject(r,claim with {First=!claim.First});
            if(claim.Second!=null){Reject(r,claim with {Second=!claim.Second});Reject(r,claim with {Trade=25});}
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(pick<0?0:2),"gil and item");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record ReturnVisitPlan(int Id,int Issuer,int Gil,int[][] Rows,ReturnVisitItem[] Items);
record ReturnVisitItem(int Id,int Count,bool Hq);
