using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"range-object-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));


int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
foreach(var row in cases.RootElement.EnumerateArray())
foreach(var order in orders){
    int V(int i)=>row.GetProperty("identity")[i].GetInt32();
    int q=V(0),stage=V(1);
    var path=Path.GetFullPath($"route-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    var op=Op();
    var kills=order.Select((j,i)=>{
        var r=row.GetProperty("enemies")[j];
        return new S.JobEnemyReceipt(45,r[0].GetInt32(),r[1].GetInt32(),20+j,20+j,i,i+1,true,true,true);
    }).ToArray();
    var e=new S.JobObjectEvent("test","10",8,op.Id,45,q,stage,V(4),V(5),V(6),V(7),V(8),0,true,false,true,true,false,true,kills);
    var x=new S.RangeObject(e,V(2),V(3),true,true,V(9),q==67598?1:0);
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
        void Bad(S.RangeObject a){
            var o=Op();var bad=a with{Event=a.Event with{Token=o.Id}};
            Check(s.ObserveRangeObject(o,bad,_=>bad,true)==-1,"invalid");rejected++;
        }
        Bad(x with{Entered=false});Bad(x with{FlagAfter=false});Bad(x with{Range=V(8)});
        Bad(x with{Received=2});Bad(x with{Item=1});
        foreach(var a in new[]{e with{FlagBefore=true},e with{Cancelled=true},e with{InteractionSucceeded=false},
            e with{ObjectId=q==67560?2006416:2006345},e with{Placement=V(8)},e with{Encounter=46},
            e with{Kills=kills[..2]},e with{Kills=[kills[0],kills[0] with{Before=1,After=2},kills[2]]},
            e with{Kills=[kills[0],kills[1],kills[2] with{Attributed=false}]}})
            Bad(x with{Event=a});
        Check(s.ObserveRangeObject(op,x,_=>x)==-1,"off");
        Check(s.ObserveRangeObject(op,x,_=>x,true)==stage+1,"complete");credits++;
        Bad(x);
    }
    using(var s=Open()){
        Check(s.ObserveRangeObject(op,x,_=>x,true)==stage+1,"retry");
        if(q==67560)Check(s.QuestTalk(Op(),q,1015197).Accepted,"rescue talk");
    }
    if(q!=67598)continue;
    foreach(int j in new[]{4,5}){
        using var s=Open();
        var o=Op();
        var t=new S.ItemCountEvent("test","10",o.Id,8,q,j,j==4?21:24,j==4?1011935:1015046,398,
            j==4?5810995:5931060,2001875,0,0,1,j==4?1:0,1,true,true,false,true);
        foreach(var a in new[]{t with{Attempt=9},t with{Target=0},t with{Cancelled=true},t with{Successful=false},
            t with{After=1-t.After},t with{Trade=false},t with{Item=0}}){
            var y=Op();var b=a with{Token=y.Id};
            Check(s.ObserveDragonTrade(y,b,_=>b,true)==-1,"bad trade");rejected++;
        }
        Check(s.ObserveDragonTrade(o,t,_=>t)==-1,"off trade");
        Check(s.ObserveDragonTrade(o,t,_=>t,true)==(j==4?5:255),"trade");
        var again=Op();var repeat=t with{Token=again.Id};
        Check(s.ObserveDragonTrade(again,repeat,_=>repeat,true)==-1,"duplicate trade");
        credits++;
    }
    using var after=Open();
    var p=after.GetQuestSnapshot(Op()).Active.Single();
    Check(p.Seq==255 && p.Counters.GetValueOrDefault("UI8BH")==0,"spent");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
