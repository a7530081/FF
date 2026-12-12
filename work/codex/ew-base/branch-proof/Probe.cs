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
var plans=JsonSerializer.Deserialize<ForkEvidencePlan[]>(File.ReadAllBytes("forkevidence.json"))!;
int high=0;
const int first=69901;
for(int run=0;run<5;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"forkevidence-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachForkEvidence(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run==0?69900:run==1?69902:69894,80);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>t.Id==(run==0?69901:run==1?69903:69904))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.ForkEvidenceRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        int Qty(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==36039 && !x.Hq).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.ForkEvidenceReceipt V(R.ForkEvidenceRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.ForkEvidenceReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitForkEvidence(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.ForkEvidenceReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id==69901?2601:p.Id==69903?2604:2606};
        if(p.Id==69904)claim=claim with {Menu=run-1,Item=2003180,Qty=1,Earlier=2605};
        if(p.Id==69903)claim=claim with {Source=962,Arrived=true};
        void Step(R.ForkEvidenceReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitForkEvidence(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=-1}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Arrived!=null){Reject(r,e with {Source=844});Reject(r,e with {Arrived=false});}
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=0});}
            if(e.Emote!=null)Reject(r,e with {Emote=0});
            if(e.Located!=null){Reject(r,e with {Located=null});Reject(r,e with {Effect=false});}
            if(e.Film!=null)Reject(r,e with {Film=null});
            Reject(r,e with {StageComplete=false});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        int combo=run;
        for(int index=0;index<groups.Count-1;index++){
            var group=groups[index].ToList();
            var x=group[combo%group.Count];combo/=group.Count;
            var e=V(x);
            if(x.Kind==15)e=e with {Source=962,Arrived=true};
            if(x.Level==0)e=e with {Located=true,Effect=true};
            if(x.Kind==2)e=e with {Emote=25};
            if(p.Id==69904 && x.Stage==6)e=e with {Item=2003180,Qty=1};
            Step(e,groups[index+1].Key);
        }
        using(var r=Open()){
            Reject(r,claim with {Film=null});Reject(r,claim with {StageComplete=false});
            if(p.Id==69904){
                Reject(r,claim with {Menu=0});Reject(r,claim with {Menu=4});
                Reject(r,claim with {Earlier=null});Reject(r,claim with {Qty=2});Reject(r,claim with {Item=null});
            }
            if(p.Id==69903)Reject(r,claim with {Arrived=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(p.Id==69904?2:0),"gil and item");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record ForkEvidencePlan(int Id,int Issuer,int Gil,int[][] Rows,ForkEvidenceItem[] Items);
record ForkEvidenceItem(int Id,int Count,bool Hq);
