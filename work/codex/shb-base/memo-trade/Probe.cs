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
var plans=JsonSerializer.Deserialize<MemoCollectionPlan[]>(File.ReadAllBytes("memocollection.json"))!;
int high=0,badProof=0,quantityDenied=0;
var coverage=new HashSet<string>();
const int first=68829;
for(int run=0;run<60;run++){
    foreach(var firstId in new[]{first,68852}){
    if(firstId==first && run>=42)continue;

    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"memocollection-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachMemoCollection(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,firstId==first?70:73);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>p.Id==firstId)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.MemoCollectionRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        bool hq=false;
        int item=p.Id==first?26827:7569;
        int target=p.Id==first?3:6,stock=0;
        var splits=(from a in Enumerable.Range(1,4) from b in Enumerable.Range(1,5-a) select new[]{a,b,6-a-b}).ToArray();
        Check(splits.Length==10,"splits");
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.MemoCollectionReceipt V(R.MemoCollectionRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true,true);
        R.MemoEvidence Evidence(R.MemoCollectionReceipt e){
            var read=e.Note==null?null:new R.MemoRead(k,"read-"+e.Event,2002717,5010000,run/6<=3?10:11,815,19,
                1,e.Before!.Value,e.Before.Value,true,true,false);
            var a=e.Row.Scene==5?new R.MemoAnswer(k,"answer-"+e.Event,5,7943706,2,true,false):null;
            var trade=e.Row.Stage==255?new R.MemoExchange(k,"trade-"+e.Event,1028976,21,2002618,3,true,22,true,false):null;
            return new(k,e.Event,read!=null,read,a,trade==null?true:null,trade);
        }
        void DenyProof(R r,R.MemoCollectionReceipt e,Func<R.MemoEvidence,R.MemoEvidence?> edit){
            var bad=e with {Event=Op().Id};
            var proof=edit(Evidence(bad));
            r.AttachMemoEvents((key,id)=>proof);
            var op=new Operation(bad.Event,k.Owner,k.Actor);
            var res=Retry(()=>r.VisitMemoCollection(op,bad,_=>bad,true));
            Check(!res.Accepted && res.Reward==null,"bad proof");badProof++;
        }
        QuestOutcome Send(R r,R.MemoCollectionReceipt e,bool stale=false){
            if(p.Id==first)r.AttachMemoEvents((key,id)=>stale?null:Evidence(e));
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitMemoCollection(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.MemoCollectionReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id==first?null:"1995",Item=p.Id==first?2002618:2002538,Before=target,After=0,Change=-target};
        void Step(R.MemoCollectionReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitMemoCollection(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            Reject(r,e with {Active=false});Reject(r,e with {Item=0});
            Reject(r,e with {Before=e.Before+1,After=e.After+1});
            if(e.Row.Bit>0){
                Reject(r,e with {Change=0,After=e.Before});
                Reject(r,e with {Change=target+1,After=e.Before+target+1});
                if(p.Id==first){
                    DenyProof(r,e,_=>null);
                    DenyProof(r,e,z=>z with {Acquired=false});
                    DenyProof(r,e,z=>z with {ReadObserved=null});
                    DenyProof(r,e,z=>z with {Event="other"});
                    if(e.Note!=null){
                        DenyProof(r,e,z=>z with {Read=null});
                        DenyProof(r,e,z=>z with {Read=z.Read! with {Slot=9}});
                        DenyProof(r,e,z=>z with {Read=z.Read! with {BL=0}});
                        DenyProof(r,e,z=>z with {Read=z.Read! with {BHAfter=z.Read.BHBefore+1}});
                        DenyProof(r,e,z=>z with {Read=z.Read! with {Key=k with {Attempt=99}}});
                    }
                    if(e.Row.Scene==5){
                        DenyProof(r,e,z=>z with {Answer=null});
                        DenyProof(r,e,z=>z with {Answer=z.Answer! with {Answer=1,Cancelled=true}});
                        DenyProof(r,e,z=>z with {Answer=z.Answer! with {Answer=3,Cancelled=true}});
                        DenyProof(r,e,z=>z with {Answer=z.Answer! with {Cancelled=true}});
                    }
                    Reject(r,e with {Binding=0});Reject(r,e with {NoteTarget=0});
                    Reject(r,e with {Note=2002618});Reject(r,e with {NoteScene=5});
                    Reject(r,e with {Row=e.Row with {Slot=11,Actor=5010000,Kind=8}});
                    if(e.Row.Scene==5){Reject(r,e with {Answer=1});Reject(r,e with {Answer=3});Reject(r,e with {Answer=null});}
                }
                if(p.Id==68852){
                    int badTotal=e.Count==1?6:5;
                    Reject(r,e with {After=badTotal,Change=badTotal-e.Before});quantityDenied++;
                    if(e.Count==0){Reject(r,e with {After=6,Change=6});quantityDenied++;}
                }
            }
            if(e.Film!=null)Reject(r,e with {Film="wrong"});
            Reject(r,e with {StageComplete=!e.StageComplete});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        string order="";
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
                int change=x.Bit==0?0:p.Id==first?1:splits[run/6][j];
                e=e with {Item=p.Id==first?2002618:2002538,Before=stock,Change=change,After=stock+change};
                if(p.Id==first){
                    e=e with {Binding=x.Scene switch {3=>7943702,5=>7943706,7=>7943707,_=>null},Answer=x.Scene==5?2:null};
                    if(run/6>0 && j==(run/6-1)%3)e=e with {Note=2002717,NoteTarget=5010000,NoteScene=19};
                }
                if(p.Id==first)order+=x.Scene.ToString();
                stock+=change;
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Before=target-1,Change=1-target});Reject(r,claim with {Item=0});
            Reject(r,claim with {After=1,Change=1-target});
            Reject(r,claim with {Film="wrong"});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            if(p.Id==first){
                DenyProof(r,claim,z=>z with {Trade=null});
                DenyProof(r,claim,z=>z with {Trade=z.Trade! with {Scene=22}});
                DenyProof(r,claim,z=>z with {Trade=z.Trade! with {Count=2}});
                DenyProof(r,claim,z=>z with {Trade=z.Trade! with {TradeConfirmed=null}});
                DenyProof(r,claim,z=>z with {Trade=z.Trade! with {RewardConfirmed=false,TradeCancelled=true}});
                DenyProof(r,claim,z=>z with {Trade=z.Trade! with {TradeCancelled=true}});
                DenyProof(r,claim,z=>z with {Trade=z.Trade! with {Key=k with {Attempt=99}}});
                coverage.Add(order+"/"+(run/6));
            }
            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Contents(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;if(hq)high++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+(p.Id==first?1:3),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries,badProof,quantityDenied,orders=coverage.Count}));
record MemoCollectionPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,MemoCollectionItem[] Items);
record MemoCollectionItem(int Id,int Count,bool Hq);
