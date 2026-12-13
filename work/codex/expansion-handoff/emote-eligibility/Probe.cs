using Reimagined.Runs;
using R=Reimagined.Runs.EmoteEligibility;
using System.Text.Json;
int checks=0,matched=0,denied=0;
void Check(bool ok){checks++;if(!ok)throw new Exception("check "+checks);}
foreach(var (q,e,k) in new[]{(67775,122,306),(67777,121,305),(68016,154,68016),(68498,166,68498),
    (68558,172,68558),(68612,183,68612),(68684,190,68684),(69602,231,69602),(69502,0,0)})
for(int flags=0;flags<16;flags++){
    var log=new ClientQuestLog();
    var c=new Career{CharacterId="a",ClientQuests=log};
    if((flags&1)!=0)log.Completed.Add(q);
    if((flags&2)!=0)c.RewardedQuestIds.Add(q);
    if((flags&4)!=0)log.Active.Add(q,new QuestProgress{Seq=255});
    var actor=(flags&8)==0?"a":"b";
    var before=JsonSerializer.Serialize(c);
    Check(R.Inspect(c,actor,q)==null);
    var value=R.Inspect(c,actor,q,true);
    if(flags==3 && e!=0){
        Check(value==(q==k?new R.Candidate(e,null,q):new R.Candidate(e,k,null)));matched++;
    }else{Check(value==null);denied++;}
    Check(value==R.Inspect(c,actor,q,true));
    Check(before==JsonSerializer.Serialize(c));
}
Check(R.Inspect(null,"a",67775,true)==null);
Check(R.Inspect(new Career{CharacterId="a"},"a",67775,true)==null);
Console.WriteLine(JsonSerializer.Serialize(new{checks,matched,denied}));
