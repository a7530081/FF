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
var plans=JsonSerializer.Deserialize<PortLedgerProofPlan[]>(File.ReadAllBytes("portledgerproof.json"))!;
int high=0,distributions=0,capacityDenied=0,qualityDenied=0;
void Enumerate(int at,int total){
    if(at==9){Check(total==15,"invalid terminal");distributions++;return;}
    for(int add=1;add<=15;add++){
        bool fits=R.PortQuantityFits(at<3?2:4,at<3?at:at-3,total,add,total+add);
        bool possible=at==8?add==15-total:add<=15-total-(8-at);
        if(fits!=possible)throw new InvalidDataException($"capacity {at}/{total}/{add}");
        if(fits)Enumerate(at+1,total+add);
    }
}
Enumerate(0,0);
Check(distributions==3003,"positive integer compositions");
Check(!R.PortQuantityFits(2,0,0,8,8) && !R.PortQuantityFits(2,0,0,15,15)
    && !R.PortQuantityFits(2,2,2,8,10) && !R.PortQuantityFits(4,4,7,8,15),"bounds");
const int first=68014;
for(int run=0;run<30;run++){
    foreach(var firstId in new[]{first,68483,68069}){
    if(firstId==68069 && run>=6 || firstId==first && run>=5)continue;

    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"portledgerproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachPortLedgerProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId==68483?68057:firstId-1,firstId==first?62:67);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>p.Id==firstId)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.PortLedgerProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id==68483?run/6:run%p.Items.Length;
        bool hq=p.Items[pick].Hq;
        int item=p.Items[pick].Id;
        int Food(R r,bool quality)=>Snapshot(r).Slots.Where(x=>x.ItemId==19817 && x.Hq==quality).Sum(x=>x.Quantity);
        bool fixedHq=run>=3;
        int beforeFood,beforeOther;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            beforeFood=Food(r,fixedHq);beforeOther=Food(r,!fixedHq);prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.PortLedgerProofReceipt V(R.PortLedgerProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true,true,p.Id==68014?"QST_StmBda302":p.Id==68483 && x.Stage!=255?"QST_StmBda503":null);
        QuestOutcome Send(R r,R.PortLedgerProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitPortLedgerProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.PortLedgerProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==68014)claim=claim with {Film="1409"};
        if(p.Id==68483)claim=claim with {Item=2002177,Before=15,After=0,Change=-15};
        if(p.Id==68069)claim=claim with {FixedHq=fixedHq,Answer=run%3+1};
        int stock=0;
        void Step(R.PortLedgerProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitPortLedgerProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            Reject(r,e with {Active=false});Reject(r,e with {Layer="other"});
            if(e.Item!=null){
                Reject(r,e with {Item=0});Reject(r,e with {Change=null});
                Reject(r,e with {Before=e.Before+1,After=e.After+1});
                if(e.Change>0)Reject(r,e with {Change=0,After=e.Before});
                if(e.Change>0 && !(e.Row.Stage==4 && e.StageComplete==true)){
                    int ordinal=e.Count+(e.Row.Stage==4?3:0);
                    int impossible=8+ordinal;
                    Reject(r,e with {After=impossible,Change=impossible-e.Before});capacityDenied++;
                    if(ordinal==0){Reject(r,e with {After=15,Change=15});capacityDenied++;}
                }
                if(e.Row.Stage==4 && e.StageComplete==true)Reject(r,e with {Change=e.Change-1,After=14});
            }
            if(p.Id==68069 && e.Row.Stage==3)Reject(r,e with {Row=e.Row with {Slot=8}});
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
            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(p.Id==68483){
                    bool collect=x.Stage is 2 or 4;
                    int add=collect?((x.Stage==2?j:j+3)+run)%9<6?2:1:0;
                    if(collect && run==0)add=x.Stage==2 && j==0?7:1;
                    if(collect && run==1)add=x.Stage==4 && j==5?7:1;
                    e=e with {Item=collect?2002177:2002176,Before=stock,Change=add,After=stock+add};
                    stock+=add;
                }
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            if(p.Id==68069)r.AttachPortAwardProof((key,id)=>new(k,id,19817,1,fixedHq,true));
            Reject(r,claim with {Active=null});
            if(p.Id==68014){
                Reject(r,claim with {Layer=null});Reject(r,claim with {Active=false});
                Reject(r,claim with {Row=claim.Row with {Level=6829366}});
            }
            if(p.Id==68483){Reject(r,claim with {Item=2002176});Reject(r,claim with {Before=14,Change=-14});}
            if(p.Id==68069){Reject(r,claim with {FixedHq=null});Reject(r,claim with {Answer=4});}
            Reject(r,claim with {Film="wrong"});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Contents(r)==prior,"early");
            if(p.Id==68069){
                var witness=new R.PortAwardProof(k,claim.Event,19817,1,fixedHq,true);
                foreach(var bad in new R.PortAwardProof?[]{null,witness with {Item=19818},witness with {Qty=2},
                    witness with {Hq=!fixedHq},witness with {Hq=null},witness with {Confirmed=null},
                    witness with {Key=k with {Attempt=999}},witness with {Event="other"}}){
                    var attempt=claim with {Event=Op().Id};
                    r.AttachPortAwardProof((key,id)=>bad==null?null:bad.Event=="other"?bad:bad with {Event=id});
                    Check(!Send(r,attempt).Accepted,"quality denial");qualityDenied++;
                }
                r.AttachPortAwardProof((key,id)=>witness);
            }
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;if(hq)high++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+p.Items[pick].Count,"gil and item");
            Check(Food(r,fixedHq)==beforeFood+(p.Id==68069?1:0) && Food(r,!fixedHq)==beforeOther,"food");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries,distributions,capacityDenied,qualityDenied}));
record PortLedgerProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,PortLedgerProofItem[] Items);
record PortLedgerProofItem(int Id,int Count,bool Hq);
