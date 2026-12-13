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
var paths=new SortedSet<int>();
using(var off=new R(jobs,Path.GetFullPath("default.json"))){
    off.AttachItems(items,starter);off.AttachQuests(book);
    off.CreateCharacter(Op(),"GLA");off.BeforeContactChain(Op(),69915,82);
    Check(off.QuestAccept(Op(),69916,1038769).Entry?.Seq==1,"off");
}
for(int run=0;run<2;run++){
    var k=new R.RouteKey("offline","10",69916,run+1);
    R Open(){
        var r=new R(jobs,Path.GetFullPath($"academy-{run}.json"));
        r.AttachItems(items,starter);r.AttachQuests(book);r.AttachAcademyRoute(true);return r;
    }
    int[] ids=[35676];
    int[] Held(R r)=>ids.Select(id=>r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
    long balance;
    int[] prior;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),69915,82);
        Check(!r.QuestAccept(Op(),69916,1038769).Accepted,"accept bypass");
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Held(r);
    }
    string priorToken=Op().Id,token=Op().Id;
    var active=new R.AcademyPresence(k,token,priorToken,42,962,9033357,8948946,1038780,7,7,87,87,run==1,true,true,true,true,44,true);
    R.AcademyVisit[] steps=[
        new(k,Op().Id,0,1038769,8948880,962,true,false,true,"0,1"),
        new(k,Op().Id,1,1038771,8948883,962,true,false,true,"3",1),
        new(k,Op().Id,2,1038773,8948889,962,true,false,true,"7",5),
        new(k,Op().Id,3,1038776,8948932,962,true,false,true,"12",10),
        new(k,Op().Id,4,1038500,8869779,962,true,false,true,"22",20),
        new(k,priorToken,5,1038760,8952906,962,true,false,true,"33",31),
        new(k,token,255,1038780,8948946,962,true,false,true,"44",42,2623,active)];
    for(int i=0;i<steps.Length;i++){
        using var r=Open();
        var e=steps[i];
        var trail=steps[..i];
        Operation Token(R.AcademyVisit z)=>new(z.Id,k.Owner,k.Actor);
        void Reject(R.AcademyVisit z,bool stale=false,R.AcademyVisit[]? prev=null){
            string t=Op().Id;
            z=z with {Id=t,Proof=z.Proof is {} f?f with {Token=t}:null};
            var res=r.AcademyRoute(Token(z),[..(prev??trail),z],_=>stale?null:z,_=>z.Proof,true);
            Check(!res.Accepted && res.Reward==null,"denial "+z);denied++;
        }
        if(i==0){
            r.AttachAcademyRoute();
            Check(!r.AcademyRoute(Token(e),[e],_=>throw new Exception(),enabled:true).Accepted,"disabled");
            r.AttachAcademyRoute(true);
        }
        Check(!r.AcademyRoute(Token(e),[..trail,e],_=>throw new Exception()).Accepted,"off");
        Reject(e,true);Reject(e with {Cancelled=true});Reject(e with {Dispatched=null});
        Reject(e with {Slot=21});Reject(e with {Slot=32});Reject(e with {Scenes="17"});Reject(e with {Area=0});
        if(i==6){
            Reject(e with {Proof=null});Reject(e with {Movie=null});Reject(e with {Movie=2624});
            foreach(var bad in new[]{active with {Key=k with {Attempt=888}},active with {Previous="old"},
                active with {Slot=14},active with {Area=0},active with {Range=8948946},active with {Place=9033357},
                active with {Actor=1038760},active with {CurrentEpoch=8},active with {SceneSource=88},
                active with {ActiveBefore=null},active with {ActiveNow=false},active with {Inside=false},
                active with {Visible=null},active with {Interactive=false},active with {Scene=17},active with {Completed=null}})
                Reject(e with {Proof=bad});
            Reject(e,prev:[..trail[..5],trail[5] with {Place=0}]);
            foreach(var observed in new R.AcademyPresence?[]{null,active,active with {ActiveNow=false}}){
                var a=Op();var z=e with {Id=a.Id,Proof=active with {Token=a.Id}};
                Check(!r.AcademyRoute(a,[..trail,z],_=>z,_=>observed,true).Accepted,"stale proof");denied++;
            }
            Check(!r.QuestComplete(Op(),69916,1038780,-1).Accepted,"bypass");
        }
        Check(r.GetInventorySnapshot(Op()).Gil==balance && Held(r).SequenceEqual(prior),"early");
        if(i>0)for(int j=0;j<10;j++)Reject(e,true);
        var result=r.AcademyRoute(Token(e),[..trail,e],_=>e,_=>active,true);
        Check(result.Accepted,"advance "+i+" "+result.Reason);
        if(i==6){Check(result.Cleared && result.Reward?.Gil==1193,"reward");paid++;}
        else Check(result.Entry?.Seq==steps[i+1].Stage,"stage");
        Check(r.AcademyRoute(Token(e),[..trail,e],_=>throw new Exception(),enabled:true).Accepted,"retry");
        Reject(e);
    }
    using(var r=Open()){
        Check(r.GetInventorySnapshot(Op()).Gil==balance+1193,"balance");
        var got=Held(r);
        for(int j=0;j<ids.Length;j++)Check(got[j]==prior[j]+1,"item");
        paths.Add(run);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,paths=paths.Count}));
