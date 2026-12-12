using System.Text.Json;
using Reimagined.Runs;
Directory.SetCurrentDirectory(args.Single());
var table=new QuestObjectiveDisplay("tools/quest-objective-display/checks.json");
void Check(bool ok,string name){if(!ok)throw new InvalidDataException(name);}
var log=new ClientQuestLog();
var progress=new QuestProgress{Seq=6};
log.Active.Add(70058,progress);
Check(QuestWorkSnapshot.FromActive(log,99999) is null,"missing quest");
var nibbleChecks=0;
var baseline=progress.VarBytes();
for(int field=0;field<12;field++)
{
    string longName=QuestCatalog.CounterNames[field];
    string shortName=longName[3..];
    for(int value=0;value<16;value++)
    {
        progress.Counters.Clear();progress.Counters[longName]=value;
        var image=QuestWorkSnapshot.FromActive(log,70058)!;
        var packed=image.Packed.ToArray();
        Check(packed.Length==6 && packed[field/2]==value<<(4*(field%2)),"wrong packed index");
        Check(image.TryRead(shortName,out var shortValue) && shortValue==value &&
              image.TryRead(longName,out var longValue) && longValue==value,"name mismatch");
        for(int other=0;other<12;other++)
            if(other!=field)Check(image.TryRead(QuestCatalog.CounterNames[other],out var untouched) && untouched==0,"overlap");
        nibbleChecks++;
    }
}
progress.Counters.Clear();
var case70058=0;
for(int a=0;a<=255;a++)
{
    progress.Counters["UI8AL"]=a&15;
    progress.Counters["UI8AH"]=a>>4;
    var snap=QuestWorkSnapshot.FromActive(log,70058)!;
    Check(snap.Packed[0]==a,"wrong byte A");
    foreach(int index in new[]{5,6,7})
    {
        bool expected=index==5?(a>>4)>=1:index==6&&(a&15)>=1;
        Check(table.Checked(snap,index,seqZero:0,enabled:true)==expected,"70058 unguarded");
        Check(table.Checked(snap,index,seqZero:6,enabled:true)==false,"70058 guarded");
        Check(table.Checked(snap,index,enabled:true)==(expected?(bool?)null:false),"70058 unknown guard");
        Check(table.Checked(snap,index,seqZero:0) is null,"must be off");
        case70058++;
    }
}
var frozen=QuestWorkSnapshot.FromActive(log,70058)!;
progress.Counters.Clear();progress.Seq=3;
Check(frozen.Packed[0]==255 && frozen.Sequence==6,"mutable snapshot");
Check(!frozen.TryRead("GQ",out _) && !frozen.TryRead("UI8ALX",out _),"unknown field");
Check(table.Checked(frozen,9999,0,true) is null && table.Checked(frozen,5,256,true) is null,"invalid metadata");
progress.Counters["UI8AL"]=16;
Check(QuestWorkSnapshot.FromActive(log,70058) is null,"out of range");
progress.Counters.Clear();progress.Counters["unknown"]=0;
Check(QuestWorkSnapshot.FromActive(log,70058) is null,"unknown counter");
progress.Counters.Clear();progress.Seq=-1;
Check(QuestWorkSnapshot.FromActive(log,70058) is null,"bad sequence");
progress.Seq=0;
Check(QuestWorkSnapshot.FromActive(log,70058)!.Packed.SequenceEqual(new byte[6]),"empty legacy counters");
int comparisons=0;
foreach(string line in File.ReadLines("oracle.jsonl"))
{
    var w=JsonSerializer.Deserialize<int[]>(line)!;
    int quest=w[0],objective=w[1],packed=w[2];
    var model=new QuestProgress{Seq=6};
    model.Counters["UI8AL"]=packed&15;
    model.Counters["UI8AH"]=packed>>4;
    var snap=QuestWorkSnapshot.Capture(quest,model)!;
    Check(table.Checked(snap,objective,6,true)==(w[3]!=0),"original guarded");
    Check(table.Checked(snap,objective,7,true)==(w[4]!=0),"original unguarded");
    bool? consensus=w[3]==w[4]?w[3]!=0:null;
    Check(table.Checked(snap,objective,enabled:true)==consensus,"original agreement");
    comparisons+=3;
}
File.WriteAllText("result.json",JsonSerializer.Serialize(new{nibbleChecks,pairsFor70058=256,indicesFor70058=case70058,comparedToOriginal=comparisons}));
