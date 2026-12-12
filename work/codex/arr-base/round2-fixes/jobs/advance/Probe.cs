using System.Text.Json;
using A=Reimagined.Runs.ClassAdvance;
var rules=JsonSerializer.Deserialize<A.Rule[]>(File.ReadAllText("rules.json"))!;
int tests=0,tested=0,ready=0,battles=0;
var open=new List<int>();
void Expect(bool b,string msg){tests++;if(!b)throw new InvalidDataException(msg);}
foreach(var q in rules){
    tested++;
    int id=q.Id;
    var done=q.Prior.ToHashSet();
    if(q.Any)done=[q.Prior.First()];
    var history=new List<A.Evidence>();
    int choice=q.ChoiceCount>0?0:-1;
    A.Result Eval()=>A.Evaluate(id,q.Job,q.Level,done,19,history,choice,true);
    Expect(A.Find(id)==null && A.Find(id,true)?.Job==q.Job,"default");
    Expect(Eval().Reason=="pending","enter "+id);
    foreach(var g in q.Goals){
        if(g.Count==0)break;
        if(g.Seq==255)foreach(var b in q.Battles){
            history.Add(new(19,id,-1,"battle",history.Count+1,b,q.EntryScenes[0],[],true,false,true,true,true,true));
            battles++;
        }
        for(int i=0;i<g.Count;i++)
            history.Add(new(19,id,g.Seq,g.Kind,history.Count+1,g.Targets[g.Distinct?i:0],g.Action,g.Items,true,false,true));
    }
    Expect(!A.Evaluate(id,q.Job,q.Level,done,19,history,choice).Ready,"off");
    Expect(A.Evaluate(id,q.Job,q.Level-1,done,19,history,choice,true).Reason=="ineligible","level");
    Expect(A.Evaluate(id,"OTHER",q.Level,done,19,history,choice,true).Reason=="ineligible","class");
    foreach(int prev in done.ToArray()){
        done.Remove(prev);
        Expect(Eval().Reason=="ineligible","prerequisite");
        done.Add(prev);
    }
    if(q.Sibling!=0){done.Add(q.Sibling);Expect(Eval().Reason=="ineligible","sibling");done.Remove(q.Sibling);}
    done.Add(id);Expect(Eval().Reason=="ineligible","paid");done.Remove(id);
    var result=Eval();
    if(q.Goals.Any(g=>g.Count==0)){
        open.Add(id);Expect(result.Reason=="open" && !result.Ready,"open "+id);
    }else{
        Expect(result.Ready && result.Skill==q.Skill && result.SystemRewards.SequenceEqual(q.SystemRewards),"ready "+id+" "+result.Reason);
        ready++;
        if(q.Any)foreach(int alt in q.Prior){
            Expect(A.Evaluate(id,q.Job,q.Level,new HashSet<int>{alt},19,history,choice,true).Ready,"any");
        }
        for(int j=0;j<q.ChoiceCount;j++)Expect(A.Evaluate(id,q.Job,q.Level,done,19,history,j,true).Ready,"choice");
        Expect(!A.Evaluate(id,q.Job,q.Level,done,19,history,q.ChoiceCount,true).Ready,"choice overflow");
        Expect(!A.Evaluate(id,q.Job,q.Level,done,19,history.SkipLast(1).ToArray(),choice,true).Ready,"no report");
    }
    for(int i=0;i<history.Count;i++){
        var e=history[i];
        var bad=new List<A.Evidence>{e with {Attempt=20},e with {Quest=0},e with {Seq=999},e with {Receipt=0},
          e with {Target=0},e with {Action=-1},e with {Success=false},e with {Cancelled=true},
          e with {ContextConfirmed=false},e with {Items=[-1]}};
        if(i>0)bad.Add(e with {Receipt=history[i-1].Receipt});
        if(e.Kind=="battle")bad.AddRange([e with {Won=false},e with {Entered=false},e with {Returned=false}]);
        if(i>0 && q.Goals.Any(g=>g.Seq==e.Seq && g.Distinct) && history[i-1].Seq==e.Seq)
            bad.Add(e with {Target=history[i-1].Target});
        foreach(var item in bad){
            history[i]=item;
            Expect(Eval().Reason is "wrong-evidence" or "unconfirmed-battle","bad evidence "+id+" "+i+" "+Eval().Reason);
        }
        history[i]=e;
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{tested,tests,ready,battles,open}));
