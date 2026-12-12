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
foreach(int id in new[]{67138,67140}){
    bool first=id==67138;
    int stage=first?2:1,slot=first?12:2,next=first?255:2;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"probe-{id}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);return svc;
    }
    var ticket=Op();
    var d=new TerritoryDispatch.Witness("offline",id,stage,5,slot,0,true,5020000,1,433,null,null);
    var v=new R.MarkerVisit("10",ticket.Id,5912488,true,false,d);
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),id-1,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        void Reject(R.MarkerVisit a,bool stale=false){
            var o=Op();
            var x=a with {EventId=o.Id};
            Check(r.SharedMarker(o,x,(_,_,_)=>stale?v:x,true)==-1,"reject "+x);denied++;
        }
        Reject(v);
        Check(r.QuestAccept(Op(),id,first?1013038:1012588).Accepted,"accept");
        if(first){Reject(v);Check(r.QuestTalk(Op(),id,1014644).Accepted,"talk");}
        Check(!r.QuestComplete(Op(),id,first?1012579:1012592,-1).Accepted,"early");
        Check(r.SharedMarker(ticket,v,(_,_,_)=>throw new Exception())==-1,"off");
        Reject(v with {Actor="11"});Reject(v with {Arrived=null});Reject(v with {Cancelled=true});
        Reject(v with {Marker=5912489});Reject(v,true);
        foreach(var bad in new[]{d with {Owner="foreign"},d with {Attempt=0},d with {SeqZero=null},
            d with {SeqZero=stage},d with {Dispatched=false},d with {Source=5000000},
            d with {Kind=0},d with {Territory=418},d with {Slot=first?2:12},
            d with {Seq=first?1:2},d with {Quest=first?67140:67138,Seq=first?1:2,Slot=first?2:12}})
            Reject(v with {Dispatch=bad});
        Check(r.SharedMarker(ticket,v,(owner,actor,q)=>owner=="offline" && actor=="10" && q==id?v:null,true)==next,"advance");
    }
    using(var r=Open()){
        Check(r.SharedMarker(ticket,v,(_,_,_)=>throw new Exception(),true)==next,"retry");
        var again=Op();
        var stale=v with {EventId=again.Id};
        Check(r.SharedMarker(again,stale,(_,_,_)=>stale,true)==-1,"duplicate");
        if(first){
            var result=r.QuestComplete(Op(),id,1012579,-1);
            Check(result.Cleared && result.Reward?.Gil==972,"reward");
            Check(!r.QuestComplete(Op(),id,1012579,-1).Accepted,"double");
            paid++;
        }else{
            foreach(int npc in new[]{1013422,1011231,1012592})Check(r.QuestTalk(Op(),id,npc).Accepted,"talk "+npc);
            Check(!r.QuestComplete(Op(),id,1012592,-1).Accepted,"missing kills");
        }
        Check(r.GetInventorySnapshot(Op()).Gil==balance+(first?972:0),"balance");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid}));
