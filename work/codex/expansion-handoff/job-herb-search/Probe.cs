using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"herb-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}

int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];

foreach(var order in orders){
    var path=Path.GetFullPath($"herbs-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    using(var s=Open()){s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),70387,6);}
    int mask=0,count=0;
    var enemy=new S.JobEnemyReceipt(19,10208575,17641,38,38,0,1,true,true,true);
    foreach(int i in order){
        var op=Op();
        var e=new S.HerbSearch("test","10",op.Id,12,70387,6,612,25+i,2013573+i,10208572+i,
            i==0?10208585:10208589,i+1,mask,mask|(1<<i),count,2003478,count,count+1,true,true,false,i==2?19:0,i==2?enemy:null);
        using(var s=Open()){
            void Bad(S.HerbSearch x){
                var o=Op();var bad=x with{Token=o.Id};
                Check(s.ObserveHerbSearch(o,bad,_=>bad,true)==-1,"invalid");rejected++;
            }
            foreach(var x in new[]{e with{Zone=0},e with{Place=e.Marker},e with{Slot=28},e with{Bit=0},
                e with{Count=9},e with{Mask=7},e with{After=mask},e with{Item=0},e with{AfterQty=count},
                e with{BeforeQty=9,AfterQty=10},e with{Active=false},e with{Cancelled=true},e with{Success=false}})Bad(x);
            if(i==2){
                Bad(e with{Enemy=null});Bad(e with{Enemy=enemy with{Attributed=false}});
                Bad(e with{Enemy=enemy with{Defeated=false}});Bad(e with{Encounter=20});
            }else Bad(e with{Enemy=enemy,Encounter=19});
            if(count>0)Bad(e with{Attempt=13});
            Check(s.ObserveHerbSearch(op,e,_=>e)==-1,"off");
            count++;mask=e.After;
            Check(s.ObserveHerbSearch(op,e,_=>e,true)==(count==3?7:6),"credit");
            Bad(e);credits++;
        }
        using var after=Open();
        Check(after.ObserveHerbSearch(op,e,_=>e,true)==(count==3?7:6),"retry");
        var p=after.GetQuestSnapshot(Op()).Active.Single();
        Check(p.Counters.GetValueOrDefault(count==3?"UI8BH":"UI8CH")==count,"balance");
    }
    using var done=Open();
    Check(done.QuestTalk(Op(),70387,1046381).Accepted,"next talk");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
