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
var plans=JsonSerializer.Deserialize<CargoVisitPlan[]>(File.ReadAllBytes("cargovisit.json"))!;
int high=0;
const int first=69176;
foreach(bool hq in new[]{false,true})for(int run=0;run<(hq?72:78);run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"cargovisit-{first}-{run}-{hq}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachCargoVisit(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<72?69175:69180,run<72?78:79);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==69181)==(run>=72))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.CargoVisitRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run/18;
        int Qty(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==(pick<0?27874:p.Items[pick].Id) && x.Hq==(p.Id==69176 && hq)).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.CargoReceipt V(R.CargoVisitRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.CargoReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitCargoVisit(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.CargoReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==69176)claim=claim with {Quality=new(new(k.Quest,k.Attempt,k.Actor,claim.Event,-1),
            new(27874,1,hq?1:3,2,hq?4:2),true,false,true)};
        void Step(R.CargoReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitCargoVisit(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=1});}
            if(e.Before!=null){Reject(r,e with {Before=e.Before-1});Reject(r,e with {Qty=6});}
            if(e.Action!=null)Reject(r,e with {Action=null});
            if(e.Film!=null)Reject(r,e with {Film=0});
            if(e.Menu!=null){Reject(r,e with {Menu=4});Reject(r,e with {Row=e.Row with {Actor=2010097}});}
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.ToList();
            int rank=run%6;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                var e=V(x) with {Count=j};
                e=(p.Id,g.Key) switch{
                    (69176,2)=>e with {Item=2002611,Qty=15},
                    (69176,3)=>e with {Item=2002611,Qty=5,Before=15-5*j},
                    (69177,3)=>e with {Action=60,Menu=run/6%3+1},
                    (69181,1)=>e with {Action=12,Film=2055},
                    _=>e
                };
                Step(e,points.Count==0?next:g.Key);
                if(points.Count>0){using var r=Open();Reject(r,e with {Count=j+1,Before=e.Before-5});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=1});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            if(claim.Quality is {} quality){
                foreach(var wrong in new R.CargoDelta?[]{null,quality with {Settled=false},quality with {Cancelled=null},
                    quality with {Inventory=new(27874,1,2,2,3)},quality with {Inventory=new(27874,1,1,2,2)},
                    quality with {Isolated=false},quality with {Context=quality.Context with {Choice=0}}}){
                    var ticket=Op();
                    var bad=wrong==null?null:wrong with {Context=wrong.Context with {Operation=ticket.Id}};
                    Check(!Send(r,claim with {Event=ticket.Id,Quality=bad}).Accepted,"invalid proof");denied++;
                }
                if(hq)high++;
            }
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            if(p.Id==69176)Check(!Snapshot(r).Slots.Any(t=>t.ItemId==27874 && t.Hq!=hq),"other quality");
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(pick>=0?p.Items[pick].Count:p.Id==69176?2:0),"gil and item");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record CargoVisitPlan(int Id,int Issuer,int Gil,int[][] Rows,CargoVisitItem[] Items);
record CargoVisitItem(int Id,int Count,bool Hq);
