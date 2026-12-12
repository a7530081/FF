#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"quiz69172-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Quiz69172Path[]>(File.ReadAllText("quiz69172.json"))!;
int serial=0,threshold=0,cancel=0;
using(var cases=JsonDocument.Parse(File.ReadAllText("quiz-cases.json"))){
    foreach(var route in cases.RootElement.EnumerateObject()){
        var answers=route.Name.Select(x=>x-'0').ToArray();
        var scores=route.Value.GetProperty("scores").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
        Check(answers.Length==scores.Length,"score length");
        var expected=route.Value.GetProperty("result").GetString() switch {
            "threshold"=>R.Quiz69172State.Threshold,"cancel"=>R.Quiz69172State.Cancel,
            _=>throw new InvalidDataException("unknown route")
        };
        for(int j=1;j<=answers.Length;j++){
            var status=R.Quiz69172Score(answers[..j],out int score);
            Check(score==scores[j-1] && status==(j==answers.Length?expected:R.Quiz69172State.Waiting),"score "+route.Name);
        }
        var repeated=answers.SelectMany(a=>new[]{0,0,a}).ToArray();
        Check(R.Quiz69172Score(repeated,out int final)==expected && final==scores[^1],"repeat");
        Check(R.Quiz69172Score([..answers,1],out _)==R.Quiz69172State.Invalid,"continued");
        if(expected==R.Quiz69172State.Threshold)threshold++;else cancel++;
    }
}
Check(threshold==97 && cancel==86,"case counts");
void Replay(R.Quiz69172Path path){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Quiz69172Observation? trace=null;
    R.Quiz69172Receipt? receipt=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"quiz69172-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachQuiz69172((x,s)=>trace);
        svc.AttachQuiz69172Receipt((x,s)=>receipt);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.Quiz69172Observation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            stage==2?true:null,stage==2?7001:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            receipt=null;
            if(stage==2){
                var solved=new R.Quiz69172Receipt(k,2,s.Actor,7001,14,[1,3,2,2],true,false,true,true,1);
                foreach(var bad in new R.Quiz69172Receipt?[]{null,solved with {Key=k with {Attempt=99}},
                    solved with {Stage=1},solved with {Actor=path.Steps[1].Actor},solved with {EventId=7002},
                    solved with {Scene=19},solved with {Cancelled=true},solved with {Dispatched=null},
                    solved with {Synced=null},solved with {AfterAL=0},solved with {ReachedThreshold=false}}){
                    receipt=bad;
                    var result=svc.Quiz69172Visit(Op(),k,stage,v,menu,choice,true);
                    No(result);Check(result.Reason=="missing-quiz-receipt","host evidence");
                }
                foreach(var invalid in new int[][]{[],[1,3,2],[3,2],[1,3,2,2,0],[1,3,4,2],[-1,1,3,2,2]}){
                    receipt=solved with {Answers=invalid};
                    var result=svc.Quiz69172Visit(Op(),k,stage,v,menu,choice,true);
                    No(result);Check(result.Reason=="unconfirmed-quiz-score","score gate");
                }
                receipt=solved;
                trace=good with {PuzzleSolved=null};
                No(svc.Quiz69172Visit(Op(),k,stage,v,menu,choice,true));
                trace=good;
            }
            No(svc.Quiz69172Visit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Quiz69172Visit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.Quiz69172Visit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.Quiz69172Visit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.Quiz69172Visit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Quiz69172Visit(Op(),k,stage,bad,menu,choice,true));
            var before=svc.GetInventorySnapshot(Op());
            Check(before.Gil==balance && !before.Slots.Any(x=>x.ItemId==26870),"early");
            var ok=svc.Quiz69172Visit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.Quiz69172Visit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.Quiz69172Visit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            var boxes=inv.Slots.Where(x=>x.ItemId==26870);
            Check(inv.Gil==balance+(end?1000:0) && boxes.All(x=>!x.Hq) && boxes.Sum(x=>x.Quantity)==(end?1:0),"settlement");
        }
    }
}
Replay(paths.Single());
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,threshold,cancel,routes=paths.Length}));
