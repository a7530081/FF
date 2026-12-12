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
T Retry<T>(Func<T> f){
    for(int i=0;;i++)try{return f();}catch(IOException ex) when(i<3 && (ex.HResult&65535) is 1175 or 32 or 33){retries++;Thread.Sleep(75*(i+1));}
}
var plans=JsonSerializer.Deserialize<CarryPlan[]>(File.ReadAllBytes("carry.json"))!;
int high=0;
const int first=68033;
for(int run=0;run<20;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"carry-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachCarry(true);return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),first-1,64);
        balance=r.GetInventorySnapshot(Op()).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.CarryRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?0:r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.CarryVisit V(R.CarryRow x)=>new(k,Op().Id,x,614,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.CarryVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitCarry(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.CarryVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick,MovieA=p.Id==68033?1428:null,MovieB=p.Id==68033?1429:null};
        int held=run/10+1;
        R.CarryVisit? previous=null;
        foreach(var x in rows.Where(x=>x.Stage!=255)){
            using var r=Open();
            var e=V(x);
            if(p.Id==68471)e=e with {Menu=run/4%2+1};
            else if(x.Stage<=6){
                int? payload=x.Stage switch{1 or 2=>2002072,4 or 5=>2002073,_=>(int?)null};
                e=e with {Payload=payload,Item=2002070,Before=held,After=x.Stage switch{3=>1,6=>0,_=>held}};
                held=e.After!.Value;
            }
            Check(!r.VisitCarry(new(e.Event,k.Owner,k.Actor),e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=x with {Marker=0}});Reject(r,e with {Row=x with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=x with {Slot=-1}});
            if(e.Item!=null){
                Reject(r,e with {Item=null});Reject(r,e with {Before=0});Reject(r,e with {After=9});
                if(x.Stage==2)Reject(r,e with {Before=3-e.Before,After=3-e.Before});
            }
            if(e.Payload!=null)Reject(r,e with {Payload=e.Payload==2002072?2002073:2002072});
            if(e.Menu!=null)Reject(r,e with {Menu=0});
            if(x.Stage>1)Reject(r,e with {Key=k with {Attempt=999}});
            if(previous!=null)Reject(r,previous);
            int next=rows.First(z=>z.Stage>x.Stage).Stage;
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);previous=e;
        }
        using(var r=Open()){
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});
            if(claim.MovieA!=null){Reject(r,claim with {MovieA=null});Reject(r,claim with {MovieB=null});}
            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(r.GetInventorySnapshot(Op()).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(r.GetInventorySnapshot(Op()).Gil==balance,"gil");
            if(pick>=0){Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record CarryPlan(int Id,int Issuer,int Gil,int[][] Rows,CarryItem[] Items);
record CarryItem(int Id,int Count,bool Hq);
