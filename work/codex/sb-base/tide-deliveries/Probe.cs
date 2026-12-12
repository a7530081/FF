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
var plans=JsonSerializer.Deserialize<TidePlan[]>(File.ReadAllBytes("tide.json"))!;
int high=0;
foreach(int first in new[]{68018,68021})
for(int run=0;run<20;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"tide-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachTide(true);return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),first-1,first==68018?62:63);
        balance=r.GetInventorySnapshot(Op()).Gil;
    }
    foreach(var p in plans.Where(x=>x.Id==first || x.Id==first+1)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.TideRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?0:r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.TideVisit V(R.TideRow x)=>new(k,Op().Id,x,613,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.TideVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitTide(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.TideVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        void Step(R.TideVisit e,int next){
            using var r=Open();
            Check(!r.VisitTide(new(e.Event,k.Owner,k.Actor),e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Killed!=null)Reject(r,e with {Killed=false});
            if(e.Menu!=null)Reject(r,e with {Menu=5});
            if(e.Item!=null){Reject(r,e with {Item=9});Reject(r,e with {Before=9});Reject(r,e with {After=9});}
            if(e.Acquired!=null)Reject(r,e with {Acquired=false});
            if(e.Row.Stage>1)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");
            Reject(r,e);
        }
        foreach(var row in rows.Where(x=>x.Stage!=255)){
            var v=V(row);
            if(row.Kind==9)v=v with {Killed=true,Acquired=true,Item=2002094,Before=0,After=1};
            if(p.Id==68022)v=row.Stage switch{
                1=>v with {Menu=run/5+1,Acquired=true,Item=2002243,Before=0,After=1},
                2=>v with {Item=2002243,Before=1,After=run%2},
                _=>v with {Acquired=true,Item=2002095,Before=0,After=1}};
            Step(v,rows.First(x=>x.Stage>row.Stage).Stage);
        }
        if(p.Id is 68019 or 68022)
            Step(V(rows.Last() with {Scene=p.Id==68019?16:19}) with {Item=p.Id==68019?2002094:2002095,Before=1,After=0},255);
        using(var r=Open()){
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});
            Reject(r,claim with {Row=claim.Row with {Scene=0}});
            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(r.GetInventorySnapshot(Op()).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            if(p.Id!=68022){
                var (s,m)=p.Id switch{68018=>(12,1412),68019=>(4,1413),_=>(7,1416)};
                Check(!r.TideMovie(k,s,m,true) && r.TideMovie(k,s,m,true,true),"movie");
                Check(!r.TideMovie(k,s,m,false,true) && !r.TideMovie(k,s,0,true,true),"movie denied");
            }
            Reject(r,claim);Check(r.GetInventorySnapshot(Op()).Gil==balance,"gil");
            if(pick>=0){Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record TidePlan(int Id,int Issuer,int Gil,int[][] Rows,TideItem[] Items);
record TideItem(int Id,int Count,bool Hq);
