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
var plans=JsonSerializer.Deserialize<LabObjectsProofPlan[]>(File.ReadAllBytes("labobjectsproof.json"))!;
int high=0;
const int first=70903;
for(int run=0;run<120;run++){
    foreach(var firstId in new[]{first}){


    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"labobjectsproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachLabObjectsProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,100);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.LabObjectsProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id==70904?run/24:-1;
        bool hq=false;
        int item=pick<0?44104:p.Items[pick].Id;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.LabObjectsProofReceipt V(R.LabObjectsProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.LabObjectsProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitLabObjectsProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.LabObjectsProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id switch {70903=>"3677",70904=>"LOC_NCUT_01",_=>"LOC_NCUT_01,LOC_NCUT_02,LOC_NCUT_03"},Source=p.Id==70905?1299:null,Answer=p.Id==70903?run%2+1:null};
        void Step(R.LabObjectsProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitLabObjectsProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Phase!=null){Reject(r,e with {Phase=null});Reject(r,e with {Phase=false});}
            if(e.Item!=null)Reject(r,e with {Item=e.Item+1});
            if(e.Used!=null){
                Reject(r,e with {Used=false});Reject(r,e with {Prior=true});
                Reject(r,e with {Row=e.Row with {Slot=e.Row.Slot-1,Kind=1},Used=null});
            }
            if(e.Qty!=null)Reject(r,e with {Qty=2});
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
            int stage=group[0].Stage;
            bool search=p.Id==70904 && stage is 3 or 11 || p.Id==70905 && stage==1;
            if(search)group=[group[run%group.Count]];
            int total=group.Count;
            combo=run;
            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(p.Id==70903 && stage==1)e=e with {Source=1171};
                if(p.Id==70903 && stage==4)e=e with {Source=1191};
                if(p.Id==70904 && stage==2)e=e with {Source=1186};
                if(search || p.Id==70904 && stage is 1 or 7 || p.Id==70905 && stage is 5 or 7)e=e with {Phase=true};
                if(x.Kind==8)e=e with {Used=true,Item=x.Actor switch {2014879=>2003767,2014880=>2003789,2014881=>2003768,2014909=>2003769,_=>throw new InvalidDataException()}};
                if(p.Id==70905 && stage==6)e=e with {Qty=1,Item=2003770};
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
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+(pick<0?0:p.Items[pick].Count),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record LabObjectsProofPlan(int Id,int Issuer,int Gil,int[][] Rows,JsonElement Plan,LabObjectsProofItem[] Items);
record LabObjectsProofItem(int Id,int Count,bool Hq);
