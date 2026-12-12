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
var plans=JsonSerializer.Deserialize<EscortBridgeProofPlan[]>(File.ReadAllBytes("escortbridgeproof.json"))!;
int high=0;
const int first=70842;
for(int run=0;run<60;run++){
    foreach(var firstId in new[]{first,70902}){
    if(firstId==70902 && run>=24)continue;

    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"escortbridgeproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachEscortBridgeProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,100);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>(p.Id==70902)==(firstId==70902))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.EscortBridgeProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id switch {70842=>run/6%3,70900=>run/12,_=>run/2%4};
        bool hq=false;
        int item=p.Items[pick].Id;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.EscortBridgeProofReceipt V(R.EscortBridgeProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.EscortBridgeProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitEscortBridgeProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.EscortBridgeProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id switch {70842=>"3585,3586,3587,3588,NCUT_EVENT_KINGMH108_07",70900=>"3673",_=>"3675,3676"},Source=p.Id==70842?1191:null,Phase=p.Id==70902?true:null,Answer=p.Id==70902?run%2+1:null};
        void Step(R.EscortBridgeProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitEscortBridgeProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Companion!=null){
                Reject(r,e with {Companion=null});Reject(r,e with {Phase=null});
                Reject(r,e with {Row=e.Row with {Actor=1054509,Level=11859350,Marker=11859350}});
            }
            if(e.Kills!=null)Reject(r,e with {Kills=e.Kills+1});
            if(e.Defeated!=null){
                Reject(r,e with {Defeated=false});
                Reject(r,e with {Row=e.Row with {Level=0}});
            }
            if(e.Source!=null)Reject(r,e with {Source=0});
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
            bool combat=p.Id==70842 && group[0].Stage==2 || p.Id==70902 && group[0].Stage==5;
            if(combat){
                using var t=Open();Reject(t,V(group[1]) with {Kills=0,Defeated=true,StageComplete=false});
            }
            int total=group.Count;
            combo=p.Id==70900 && group[0].Stage==4?run/6:run;
            for(int j=0;j<total;j++){
                int idx=combat && j==0?0:combo%group.Count;
                if(!combat || j>0)combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(combat)e=e with {Kills=Math.Max(0,j-1),Defeated=j>0?true:null};
                if(x.Stage==1)e=e with {Source=p.Id==70900?1207:1186};
                if(p.Id==70900 && x.Stage is 3 or 4 or 5)e=e with {Companion=1054509,Phase=true};
                if(p.Id==70902 && x.Stage==3)e=e with {Source=1207};
                if(p.Id==70902 && x.Stage==7)e=e with {Source=1191};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Source=0});
            Reject(r,claim with {Answer=3});Reject(r,claim with {Phase=claim.Phase==null?true:null});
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
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+p.Items[pick].Count,"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record EscortBridgeProofPlan(int Id,int Issuer,int Gil,int[][] Rows,JsonElement Plan,EscortBridgeProofItem[] Items);
record EscortBridgeProofItem(int Id,int Count,bool Hq);
