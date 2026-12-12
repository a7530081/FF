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
int serial=0,high=0;
(int npc,int level,int bit,string field)[] a=[
    (1013498,5885258,1,"UI8BL"),(1012359,5857497,2,"UI8AL"),(1012360,5857501,3,"UI8BH")];
int[] ids=[10705,10747,10789,10873,5825];
foreach(var order in new[]{"012","021","102","120","201","210"})
for(int pick=0;pick<5;pick++){
    var k=new R.RouteKey("offline","10",67129,++serial);
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"cheer-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);return svc;
    }
    long balance;
    var ticket=Op();
    var claim=new R.CheerProof(k,ticket.Id,255,401,1012060,5814139,null,null,null,null,null,3,3,true,false,pick);
    void Reject(R r,R.CheerProof e,bool stale=false){
        var o=Op();
        var v=e with {Event=o.Id};
        Check(!r.CheerVisit(o,v,_=>stale?e:v,true).Accepted,"denial "+v);denied++;
    }
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),67128,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),67129,1012060).Accepted,"accept");
    }
    for(int i=0;i<3;i++){
        using var r=Open();
        var x=a[order[i]-'0'];
        var o=Op();
        var e=new R.CheerProof(k,o.Id,1,401,x.npc,x.level,30,x.bit,x.field,0,false,i,i+1,true,false,null);
        Reject(r,claim);Reject(r,e with {Action=4220});Reject(r,e with {PriorFlag=true});
        Reject(r,e with {Npc=1013499});Reject(r,e with {Level=5885259});Reject(r,e with {Bit=4});
        Reject(r,e with {Value=1});Reject(r,e with {Before=i+1});Reject(r,e with {Cancelled=true});
        Reject(r,e with {Area=419});Reject(r,e with {Key=k with {Actor="11"}});Reject(r,e,true);
        Check(!r.CheerVisit(o,e,_=>throw new Exception()).Accepted,"off");
        var result=r.CheerVisit(o,e,_=>e,true);
        Check(result.Accepted && result.Entry?.Seq==(i==2?255:1),"credit "+i);
        Check(r.CheerVisit(o,e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(r,e with {Before=i+1,After=i+2});
    }
    using(var r=Open()){
        Reject(r,claim with {Choice=5});Reject(r,claim with {Npc=1013498});Reject(r,claim,true);
        var done=r.CheerVisit(ticket,claim,_=>claim,true);
        Check(done.Cleared && done.Reward?.Gil==545,"pay");
        Check(r.CheerVisit(ticket,claim,_=>throw new Exception(),true).Cleared,"retry payment");
        paid++;if(pick<4)high++;
    }
    using(var r=Open()){
        Reject(r,claim);
        var inv=r.GetInventorySnapshot(Op());
        Check(inv.Gil==balance+545,"gil");
        Check(inv.Slots.Where(s=>s.ItemId==ids[pick] && s.Hq==(pick<4)).Sum(s=>s.Quantity)==(pick<4?1:5),"item");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,high}));
