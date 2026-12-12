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
var plans=JsonSerializer.Deserialize<TableRoundPlan[]>(File.ReadAllBytes("tableround.json"))!;
int high=0;
var deck=Enumerable.Range(1,9).ToArray();
int dealt=0;
void Deals(int i){
    if(i==6){
        int opponent=deck.Take(3).Sum(),player=deck.Skip(3).Take(3).Sum();
        var h=new R.HandProof(7,1,deck[0],deck[1],deck[2],deck[3],deck[4],deck[5],1);
        Check(h.Won(2)==(player>opponent) && (h with {Answer=2}).Won(2)==(player<opponent),"sum");
        dealt++;return;
    }
    for(int j=i;j<9;j++){
        (deck[i],deck[j])=(deck[j],deck[i]);Deals(i+1);(deck[i],deck[j])=(deck[j],deck[i]);
    }
}
Deals(0);Check(dealt==60480,"deals");
const int first=68823;
for(int run=0;run<8;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"tableround-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachTableRound(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,68822,70);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.OrderBy(t=>t.Id)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.TableRoundRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        const int pick=-1;
        int[] Qty(R r){
            var inv=Snapshot(r);
            return p.Items.Select(id=>inv.Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
        }
        int[] prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.TableReceipt V(R.TableRoundRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.TableReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitTableRound(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.TableReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};


        void Step(R.TableReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitTableRound(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Hand is {} h){
                Reject(r,e with {Hand=null});
                Reject(r,e with {Hand=h with {Answer=3-h.Answer}});
                Reject(r,e with {Hand=h with {Scene=16-h.Scene}});
                Reject(r,e with {Hand=h with {Start=2}});
                Reject(r,e with {Hand=h with {A=h.B}});
                Reject(r,e with {Hand=h with {F=10}});
                Reject(r,e with {Hand=new(h.Scene,1,1,5,9,2,6,7,1)});
            }
            if(e.Emote!=null){Reject(r,e with {Emote=22});Reject(r,e with {Range=e.Row.Marker});}
            if(e.ItemA!=null){Reject(r,e with {ItemB=null});Reject(r,e with {ItemA=e.ItemB});}
            if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
            if(e.Menu!=null)Reject(r,e with {Menu=3});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.ToList();
            var e=V(g.Single());
            if(p.Id==68823 && g.Key==2)e=e with {Menu=run%2+1};
            if(p.Id==68824){
                if(g.Key is 2 or 3){
                    int scene=2*g.Key+3;
                    bool higher=(run>>(g.Key-2)&1)==0;
                    e=e with {Dispatched=true,Hand=higher?new R.HandProof(scene,1,2,1,3,4,6,8,1):new R.HandProof(scene,1,6,9,4,2,1,5,2)};
                }
                if(g.Key is 4 or 6)e=e with {Dispatched=true};
                if(g.Key==5)e=e with {Emote=11,Range=7929707};
            }
            if(p.Id==68825)e=g.Key==3?e with {Menu=run%2+1}:e with {ItemA=2002576,ItemB=2002577};
            Step(e,next);
        }
        using(var r=Open()){
            if(p.Id!=68825){Reject(r,claim);claim=claim with {Menu=run/2%2+1};Reject(r,claim with {Menu=3});}
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r).SequenceEqual(prior),"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");
            Check(Qty(r).SequenceEqual(prior.Select(i=>i+1)),"fixed");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record TableRoundPlan(int Id,int Issuer,int Gil,int[][] Rows,int[] Items);
