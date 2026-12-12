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
foreach(bool first in new[]{true,false})
foreach(var order in first?new[]{"012","021","102","120","201","210"}:new[]{"01","10"})
for(int pick=first?0:-1;pick<(first?4:0);pick++){
    var (id,stage,range,slot,npc,level)=first?(67123,4,5856600,4,1012340,5856583):(67140,5,5853266,10,1012592,5853265);
    var k=new R.RouteKey("offline","10",id,++serial);
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"patrol-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);return svc;
    }
    long balance;
    var ticket=Op();
    var claim=new R.PatrolEvent(k,ticket.Id,397,stage,range,-1,npc,level,order.Length,null,true,false,pick,first?26:null,true);
    void Reject(R r,R.PatrolEvent e,bool stale=false){
        var o=Op();
        var v=e with {Token=o.Id};
        Check(!r.Patrol(o,v,_=>stale?e:v,true).Accepted,"denial "+v);denied++;
    }
    R.PatrolEvent Death(int j,int before)=>new(k,Op().Id,397,stage,range,slot+1+j,
        (first?4377:4383)+j,(first?5856587:5887477)+j,before,null,true,false);
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),id-1,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),id,first?1011231:1012588).Accepted,"accept");
        if(!first){
            var move=Op();
            var w=new TerritoryDispatch.Witness(k.Owner,id,1,k.Attempt,2,0,true,5020000,1,433,null,null);
            var v=new R.MarkerVisit(k.Actor,move.Id,5912488,true,false,w);
            Check(r.SharedMarker(move,v,(_,_,_)=>v,true)==2,"arrival");
        }
        foreach(int contact in first?new[]{1012334,1012404,1012338}:new[]{1013422,1011231,1012592})
            Check(r.QuestTalk(Op(),id,contact).Accepted,"talk "+contact);
        var o=Op();
        var e=new R.PatrolEvent(k,o.Id,397,stage,range,slot,5000000,range,0,false,true,false);
        Reject(r,Death(0,0));Reject(r,e with {PriorFlag=true});Reject(r,e with {Range=0});
        Check(!r.Patrol(o,e,_=>throw new Exception()).Accepted,"off");
        Check(r.Patrol(o,e,_=>e,true).Accepted,"trigger");
        Reject(r,e);
    }
    for(int i=0;i<order.Length;i++){
        using var r=Open();
        var e=Death(order[i]-'0',i);
        var o=new Operation(e.Token,k.Owner,k.Actor);
        Reject(r,claim);Reject(r,e with {Level=range});Reject(r,e with {Actor=0});Reject(r,e with {Slot=0});
        Reject(r,e with {Area=0});Reject(r,e with {AL=i+1});Reject(r,e with {Confirmed=null});
        Reject(r,e with {Cancelled=true});Reject(r,e with {Key=k with {Attempt=100}});Reject(r,e,true);
        Check(r.Patrol(o,e,_=>e,true).Accepted,"death");
        Check(r.Patrol(o,e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(r,e with {AL=i+1});
    }
    using(var r=Open()){
        Check(!r.QuestComplete(Op(),id,npc,pick).Accepted,"bypass");
        Reject(r,claim with {ReportReady=null});Reject(r,claim with {Rescue=1});Reject(r,claim with {Level=0});
        Reject(r,claim with {Choice=9});Reject(r,claim with {Key=k with {Attempt=100}});Reject(r,claim,true);
        Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
        var done=r.Patrol(ticket,claim,_=>claim,true);
        Check(done.Cleared && done.Reward?.Gil==(first?658:753),"pay "+id);
        Check(r.Patrol(ticket,claim,_=>throw new Exception(),true).Cleared,"retry payment");
        paid++;if(first && pick<3)high++;
    }
    using(var r=Open()){
        Reject(r,claim);
        var inv=r.GetInventorySnapshot(Op());
        Check(inv.Gil==balance+(first?658:753),"gil");
        int reward=first?new[]{10810,10894,10936,5825}[pick]:10074;
        Check(inv.Slots.Where(s=>s.ItemId==reward && s.Hq==(first && pick<3)).Sum(s=>s.Quantity)==(pick==3?5:1),"item");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,high}));
