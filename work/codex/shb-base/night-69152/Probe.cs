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
var plans=JsonSerializer.Deserialize<NightSearchPlan[]>(File.ReadAllBytes("nightsearch.json"))!;
int high=0;
const int first=69152;
for(int run=0;run<6;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"nightsearch-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachNightSearch(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<2?69151:69155,77);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>t.Id==(run<2?69152:69156))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.NightSearchRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.NightReceipt V(R.NightSearchRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.NightReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitNightSearch(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.NightReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=p.Id==69152?claim with {TradeScene=39,Item=2002561,Qty=1}:claim with {Film=2033};
        void Step(R.NightReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitNightSearch(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Status!=null){
                Reject(r,e with {Status=0});Reject(r,e with {Found=false});
                foreach(int id in new[]{2009914,2009915,1029758})Reject(r,e with {Row=e.Row with {Actor=id}});
            }
            if(e.TradeScene!=null)Reject(r,e with {TradeScene=39});
            if(e.Item!=null)Reject(r,e with {Qty=0});
            if(e.Action!=null)Reject(r,e with {Action=null});
            if(e.Film!=null)Reject(r,e with {Film=2032,Film2=2031});
            if(e.Menu!=null)Reject(r,e with {Menu=0});
            if(e.Dispatch!=null){Reject(r,e with {Dispatch=null});Reject(r,e with {Second=3});}
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var x in rows.Where(x=>x.Stage!=255)){
            var e=V(x);
            e=(p.Id,x.Stage) switch{
                (69152,4)=>e with {Action=21,Status=1152,Found=true,Item=2002561,Qty=1},
                (69152,5)=>e with {TradeScene=32,Item=2002561,Qty=1,Menu=run+1},
                (69156,1)=>e with {Action=50,Film=2031,Film2=2032},
                (69156,2)=>e with {Action=35,Dispatch=true,Menu=1+(run-2)/2,Second=1+run%2},
                _=>e
            };
            Step(e,rows.First(y=>y.Stage>x.Stage).Stage);
        }
        using(var r=Open()){
            if(p.Id==69152){Reject(r,claim with {TradeScene=32});Reject(r,claim with {Item=null});}
            else Reject(r,claim with {Film=2032});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record NightSearchPlan(int Id,int Issuer,int Gil,int[][] Rows,NightSearchItem[] Items);
record NightSearchItem(int Id,int Count,bool Hq);
