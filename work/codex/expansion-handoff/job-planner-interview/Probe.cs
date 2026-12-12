using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"planner-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}

int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
int[] npcs=[1000146,1000184,1001276], places=[1141124,1141175,2257767];
string[] fields=["UI8BL","UI8AL","UI8BH"];
foreach(var order in orders){
    string path=Path.GetFullPath($"interview-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    using(var s=Open()){s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),68099,1);}
    int mask=0,count=0;
    foreach(int i in order){
        var op=Op();
        var e=new S.JobInterview("test","10",12,op.Id,68099,1,i,npcs[i],132,places[i],i+1,mask,mask|(1<<i),true,true,true,true,false);
        using(var s=Open()){
            var p=s.GetQuestSnapshot(Op()).Active.Single();
            Check(p.Seq==1 && p.Counters.GetValueOrDefault("UI8AH")==count,"sum");
            for(int j=0;j<3;j++)Check(p.Counters.GetValueOrDefault(fields[j])==((mask>>j)&1),"field");
            void Bad(S.JobInterview x){
                var o=Op();var bad=x with{Token=o.Id};
                Check(s.ObserveJobInterview(o,bad,(_,_,_)=>bad,true)==-1,"bad");rejected++;
            }
            Bad(e with{Npc=1021871});Bad(e with{Placement=6877322});Bad(e with{Zone=131});
            Bad(e with{Slot=3});Bad(e with{Bit=4});Bad(e with{Cancelled=true});Bad(e with{Success=false});
            Bad(e with{After=mask});Bad(e with{Placement=places[(i+1)%3]});
            if(count>0)Bad(e with{Attempt=13});
            Check(s.ObserveJobInterview(op,e,(_,_,_)=>e)==-1,"off");
            count++;mask=e.After;
            Check(s.ObserveJobInterview(op,e,(_,_,_)=>e,true)==(count==3?2:1),"credit");
            Bad(e);credits++;
        }
        using var reopened=Open();
        Check(reopened.ObserveJobInterview(op,e,(_,_,_)=>e,true)==(count==3?2:1),"retry");
    }
    using var after=Open();
    var c=Op();var report=new S.JobContact("test","10",12,c.Id,68099,2,4,1021871,132,6877321,0,false,true,true,true,true,false,false);
    Check(after.ObserveJobContact(c,report,(_,_,_)=>report,true)==3,"report");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
