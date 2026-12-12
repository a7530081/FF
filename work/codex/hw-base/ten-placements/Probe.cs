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
int victories=0;
var rows=JsonSerializer.Deserialize<int[][]>(File.ReadAllBytes("rows.json"))!;
for(int run=0;run<6;run++){
    var k=new R.RouteKey("offline","10",67151,run+1);
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"trail-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);return svc;
    }
    long balance;
    void Reject(R r,R.TrailEvent e,bool stale=false){
        var o=Op();
        var v=e with {Token=o.Id};
        Check(!r.Trail(o,v,_=>stale?e:v,true).Accepted,"denial "+v);denied++;
    }
    void Credit(R r,R.TrailEvent e,int next){
        var o=new Operation(e.Token,k.Owner,k.Actor);
        Reject(r,e with {Area=397});Reject(r,e with {Cancelled=true});Reject(r,e,true);
        Check(!r.Trail(o,e,_=>throw new Exception()).Accepted,"off");
        Check(r.Trail(o,e,_=>e,true).Entry?.Seq==next,"credit "+e);
        Check(r.Trail(o,e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(r,e);
    }
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),67150,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),67151,1013582).Accepted,"accept");
    }
    foreach(int stage in new[]{1,3}){
        bool first=stage==1;
        int slot=first?2:12,need=first?4:6;
        var start=new R.TrailEvent(k,Op().Id,398,stage,slot,first?1012639:5000000,first?5856627:5864410,0,false,true,false,false);
        using(var r=Open()){
            if(!first){
                var talk=new R.TrailEvent(k,Op().Id,398,2,11,1013192,5864411,0,null,true,false,true);
                Reject(r,start);Reject(r,talk with {Key=k with {Attempt=999}});
                Credit(r,talk,3);
            }
            Reject(r,start with {PriorFlag=true});Reject(r,start with {Level=5856630});
            Credit(r,start,stage);
        }
        for(int i=0;i<need;i++){
            using var r=Open();
            int j=(i+run)%need;
            var x=rows[(first?0:4)+j];
            var e=start with {Token=Op().Id,Slot=slot+j+1,Actor=x[0],Level=x[1],AL=i,PriorFlag=null,StageCleared=i+1==need};
            Reject(r,e with {Key=k with {Attempt=999}});Reject(r,e with {Level=5856630});
            Reject(r,e with {StageCleared=!e.StageCleared});Reject(r,e with {AL=i+1});
            Credit(r,e,first && i+1==need?2:stage);
            Reject(r,e with {AL=i+1});
        }
        victories++;
    }
    using(var r=Open()){
        Reject(r,new R.TrailEvent(k,Op().Id,398,255,27,2006423,5856631,6,null,true,false,true));
        Check(!r.QuestComplete(Op(),67151,2006423,-1).Accepted,"unverified report");
        Check(r.GetInventorySnapshot(Op()).Gil==balance,"no reward");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,victories}));
