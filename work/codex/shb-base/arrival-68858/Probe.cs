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
var plans=JsonSerializer.Deserialize<ArrivalGatePlan[]>(File.ReadAllBytes("arrivalgate.json"))!;
int high=0;
const int first=68858;
for(int run=0;run<6;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"arrivalgate-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachArrivalGate(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<2?68857:68859,74);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==68858)==(run<2))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.ArrivalGateRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?Snapshot(r).Slots.Where(s=>s.ItemId==(p.Id==68858?26847:26850) && !s.Hq).Sum(s=>s.Quantity):Snapshot(r).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.ArrivalReceipt V(R.ArrivalGateRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.ArrivalReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitArrivalGate(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.ArrivalReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==68860)claim=claim with {Film=2004};
        void Step(R.ArrivalReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitArrivalGate(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Source!=null){Reject(r,e with {Source=e.Area});Reject(r,e with {Arrived=false});Reject(r,e with {Area=e.Source.Value});}
            if(e.Talk!=null){Reject(r,e with {Talk=null});Reject(r,e with {Agreed=false});}
            if(e.Action!=null)Reject(r,e with {Action=null});
            if(e.Film!=null)Reject(r,e with {Film=0});
            if(e.Menu!=null)Reject(r,e with {Menu=3});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var x in rows.Where(x=>x.Stage!=255)){
            var e=V(x);
            e=(p.Id,x.Stage) switch{
                (68858,1)=>e with {Source=819,Arrived=true,Film=2001},
                (68860,2)=>e with {Source=813,Arrived=true,Talk=1028303,Agreed=true,Film=2002},
                (68860,3)=>e with {Menu=run%2+1},
                (68860,4)=>e with {Action=68,Film=2003},
                _=>e
            };
            Step(e,rows.First(y=>y.Stage>x.Stage).Stage);
        }
        using(var r=Open()){
            Reject(r,claim with {Film=2003});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");
            Check(Qty(r)==prior+1,"fixed");
            if(pick>=0){Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record ArrivalGatePlan(int Id,int Issuer,int Gil,int[][] Rows,ArrivalGateItem[] Items);
record ArrivalGateItem(int Id,int Count,bool Hq);
