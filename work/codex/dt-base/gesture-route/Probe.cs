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
var plans=JsonSerializer.Deserialize<GestureRouteProofPlan[]>(File.ReadAllBytes("gesturerouteproof.json"))!;
int high=0;
const int first=70421;
for(int run=0;run<30;run++){
    foreach(var firstId in new[]{first,70425}){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"gesturerouteproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachGestureRouteProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,firstId==70425?93:92);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>(p.Id==70425)==(firstId==70425))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.GestureRouteProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id==70425?run/6:-1;
        bool hq=pick>=0 && p.Items[pick].Hq;
        int item=pick<0?43487:p.Items[pick].Id;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.GestureRouteProofReceipt V(R.GestureRouteProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.GestureRouteProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitGestureRouteProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.GestureRouteProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id switch {70422=>"3296",70425=>"3299",_=>null},
            AnswerA=p.Id==70425?run%2+1:null};
        void Step(R.GestureRouteProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitGestureRouteProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Phase!=null)Reject(r,e with {Phase=null});
            if(e.Kills!=null)Reject(r,e with {Kills=e.Kills+1});
            if(e.Defeated!=null)Reject(r,e with {Defeated=false});
            if(e.Effect!=null)Reject(r,e with {Effect=e.Effect+1});
            if(e.Source!=null)Reject(r,e with {Source=null});
            if(p.Id==70421 && e.Row.Stage is 4 or 6 or 8)Reject(r,e with {Row=e.Row with {Slot=e.Row.Slot+1,Kind=2}});
            if(e.Film!=null)Reject(r,e with {Film="wrong"});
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
            combo=run;
            bool combat=p.Id==70422 && group[0].Stage==2;
            if(combat){
                using var t=Open();
                Reject(t,V(group[1]) with {Kills=0,Defeated=true,StageComplete=false});
                var trigger=group[0];group.RemoveAt(0);
                for(int v=3;v>0;v--){int pos=combo%v;combo/=v;var enemy=group[pos];group.RemoveAt(pos);group.Add(enemy);}
                group.Insert(0,trigger);
            }
            for(int j=0;j<total;j++){
                int idx=combat?0:combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(combat)e=e with {Kills=Math.Max(0,j-1),Defeated=x.Kind==5?true:null};
                if(p.Id==70422 && x.Stage==3)e=e with {Phase=true};
                if(p.Id==70425 && x.Stage==2)e=e with {Source=1188};
                if(x.Bit>0)e=e with {Effect=x.Stage switch {3=>0,4=>0,5 when p.Id==70422 && x.Bit==3=>0,5=>1,6 when x.Bit!=3=>3,_=>2}};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Source=0});
            Reject(r,claim with {AnswerA=4});Reject(r,claim with {Effect=4});
            Reject(r,claim with {Film="wrong"});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Contents(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;if(hq)high++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+(pick<0?(p.Id==70421?1:0):p.Items[pick].Count),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record GestureRouteProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,GestureRouteProofItem[] Items);
record GestureRouteProofItem(int Id,int Count,bool Hq);
