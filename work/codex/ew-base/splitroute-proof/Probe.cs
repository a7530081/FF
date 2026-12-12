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
var plans=JsonSerializer.Deserialize<SplitRouteProofPlan[]>(File.ReadAllBytes("splitrouteproof.json"))!;
int high=0;
const int first=69984;
for(int run=0;run<12;run++){
    foreach(var firstId in new[]{first,69989}){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"splitrouteproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachSplitRouteProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,firstId==first?88:89);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>(p.Id==first)==(firstId==first))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.SplitRouteProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id==69989?run%4:-1;
        int item=pick<0?35707:p.Items[pick].Id;
        int Qty(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && !x.Hq).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.SplitRouteProofReceipt V(R.SplitRouteProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.SplitRouteProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitSplitRouteProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.SplitRouteProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id==69984?2700:p.Id==69989?2715:null,Earlier=p.Id==69984?2699:null,Menu=p.Id==69989?run/6+1:null};
        void Step(R.SplitRouteProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitSplitRouteProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Arrived!=null)Reject(r,e with {Arrived=false});
            if(e.Phase!=null)Reject(r,e with {Phase=null});
            if(e.Defeated!=null){Reject(r,e with {Defeated=false});Reject(r,e with {Range=0});}
            if(e.Source!=null)Reject(r,e with {Source=0});
            Reject(r,e with {StageComplete=!e.StageComplete});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        int combo=run;
        for(int index=0;index<groups.Count-1;index++){
            var group=groups[index].ToList();
            int total=group.Count;
            combo=p.Id==69990 && groups[index].Key==3?5-run%6:run;
            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(p.Id==69984 && x.Stage==4)e=e with {Phase=true};
                if(p.Id==69990 && x.Stage==5)e=e with {Range=8953962,Defeated=true};
                int? src=(p.Id,x.Stage) switch {(69984,2)=>956,(69984,3)=>962,_=>null};
                if(src!=null)e=e with {Source=src,Arrived=true};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Earlier=2692});Reject(r,claim with {Menu=3});Reject(r,claim with {Menu=0});Reject(r,claim with {Film=0});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(pick>=0?p.Items[pick].Count:p.Id==69984?1:0),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record SplitRouteProofPlan(int Id,int Issuer,int Gil,int[][] Rows,SplitRouteProofItem[] Items);
record SplitRouteProofItem(int Id,int Count,bool Hq);
