#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0;
var stages=new List<int>();
Operation Op()=>new($"door-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
var k=new R.RouteKey("offline","10",70272,728);
var other=k with {Attempt=729};
R.RouteLedger? ledger=new(k,0,null,null,null);
R Open(){
    var s=new R(jobs,Path.GetFullPath("door.json"));
    s.AttachItems(items,starter);
    s.AttachQuests(book);
    s.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && q==k.Quest?ledger:null);
    return s;
}
var rows=JsonSerializer.Deserialize<Row[]>(File.ReadAllText("observed.json"),new JsonSerializerOptions{PropertyNameCaseInsensitive=true})!;
R.SceneVisit Visit(Row r)=>new(k,r.Target,new(r.Scene,r.Bound,r.Created,r.Scene==28?[3052]:[]),0,true,true,true,false);
var first=new R.OpeningVisit(Visit(rows[0]),0,false,0,true,true,null);
long gil;
using(var svc=Open()){
    svc.CreateCharacter(Op(),"GLA");
    No(svc.TakeDoor(Op(),k,first,true,true));
    svc.BeforeContactChain(Op(),70271,90);
    gil=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.TakeDoor(Op(),k,first,true));
    No(svc.TakeDoor(Op(),k,first,null,true));
    No(svc.TakeDoor(Op(),k,first with {Offered=false},true,true));
    No(svc.TakeDoor(Op(),k,first with {Visit=first.Visit with {Cancelled=true}},true,true));
    var a=svc.TakeDoor(Op(),k,first,true,true);
    Check(a.Entry?.Seq==1,"offer "+a.Reason);
    stages.Add(1);
}
for(int i=1;i<=6;i++){
    var r=rows[i];
    var v=Visit(r);
    R.SceneVisit? follow=i switch{3=>v with {Cast=new(11,[],[],[3051])},6=>v with {Cast=new(29,[],[],[])},_=>null};
    var e=new R.DoorReceipt(k,i,i+1,0,false,true,true,true,v,r.Hidden,i==5?9842563:null,i==5?true:null,
        i==3?true:null,follow,follow!=null?true:null,i==6?new(k.Owner,k.Actor,k.Attempt,70272,7,new(29,"LogMessageContentOpen",90,1173),true):null);
    var op=Op();
    ledger=new(k,i,null,null,null);
    using(var svc=Open()){
        void Reject(R.DoorReceipt? x)=>No(svc.DoorContact(Op(),k,x,true));
        No(svc.DoorContact(Op(),k,e));
        ledger=new(other,i,null,null,null);Reject(e);ledger=new(k,i,null,null,null);
        foreach(var bad in new R.DoorReceipt?[]{null,e with {Key=other},e with {To=i+2},e with {AL=1},e with {Flag=true},
            e with {Advanced=null},e with {Active=false},e with {Interacted=false},e with {Hidden=[0]}})Reject(bad);
        foreach(var bad in new[]{v with {Cancelled=true},v with {Finished=false},v with {Arrived=null},v with {Key=other},
            v with {Dispatched=false},v with {Target=v.Target with {Slot=0}},v with {Target=v.Target with {Level=0}},
            v with {Cast=v.Cast with {Scene=25}},v with {Cast=v.Cast with {Created=[1]}}})Reject(e with {Visit=bad});
        if(i==2)Reject(e with {Visit=v with {Target=rows[1].Target}});
        if(i==3)Reject(e with {Confirmed=false});
        if(i==5){
            Reject(e with {InRange=null});Reject(e with {SearchRange=9842558});
            Reject(e with {Visit=v with {Target=v.Cast.Bound.Single()}});
            Reject(e with {Visit=v with {Target=v.Target with {Level=9842563}}});
            Reject(e with {Visit=v with {Cast=v.Cast with {Bound=[]}}});
        }
        if(follow!=null){
            Reject(e with {Ordered=false});Reject(e with {Follow=null});
            Reject(e with {Follow=follow with {Key=other}});Reject(e with {Follow=follow with {Finished=false}});
        }
        if(i==6){
            Reject(e with {Notice=null});Reject(e with {Notice=e.Notice! with {Attempt=729}});
            Reject(e with {Visit=follow!});Reject(e with {Visit=v with {Cast=v.Cast with {Movies=[]}}});
        }
        var ack=svc.DoorContact(op,k,e,true);
        Check(ack.Entry?.Seq==i+1 && ack.Reward==null,"stage "+i+" "+ack.Reason);
        stages.Add(i+1);
    }
    using(var reload=Open()){
        Check(reload.DoorContact(op,k,e,true).Entry?.Seq==i+1,"retry");
        No(reload.DoorContact(Op(),k,e,true));
        Check(reload.GetInventorySnapshot(Op()).Gil==gil,"payment");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,stages}));
record Row(R.SceneActor Target,int Scene,R.SceneActor[] Bound,int[] Created,int[] Hidden);
