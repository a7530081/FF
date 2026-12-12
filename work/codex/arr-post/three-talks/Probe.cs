using System.Text.Json;
using Reimagined.Runs;
using Event=Reimagined.Runs.ThreeTalks.Receipt;
var options=new JsonSerializerOptions(JsonSerializerDefaults.Web);
var plans=JsonSerializer.Deserialize<Dictionary<int,ThreeTalks.Step>>(File.ReadAllBytes("plans.json"),options)!;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/check.json"));
var rules=new QuestRules(book);
var baseline=new List<int>();
var service=new List<int>();
var pending=new List<int>();
int checks=0,orders=0;
void Require(bool ok,string why)
{
    if(!ok) throw new Exception(why);
    checks++;
}
var permutations=new[]{new[]{0,1,2},[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]};
Event From(int q,ThreeTalks.Contact p) => new(q,p.Npc,p.Instance,p.Territory,p.Scene,true);
var jobs=JobData.LoadManifest("data/jobs");
using var svc=new RunService(jobs,Path.GetFullPath("synthetic.json"));
svc.AttachQuests(book);
svc.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
int n=0;
foreach(var (id,s) in plans)
{
    var q=book.Find(id)!;
    var log=new ClientQuestLog();
    log.Active[id]=new QuestProgress{Seq=s.Sequence};
    var old=rules.Talk(log,q,s.People[0].Npc);
    Require(old.Ok && old.Entry?.Seq==255,"default behavior changed");
    baseline.Add(id);
    foreach(var order in permutations)
    {
        var p=new QuestProgress{Seq=s.Sequence};
        log.Active[id]=p;
        var hit=new HashSet<string>();
        foreach(int index in order)
        {
            var contact=s.People[index];
            var e=From(id,contact);
            var before=JsonSerializer.Serialize(p);
            Require(ThreeTalks.Credit(q,p,e)=="off","default");
            foreach(var invalid in new[]{e with {Quest=0},e with {Npc=42},e with {Instance=e.Instance+1},
                e with {Territory=0},e with {Scene=99},e with {Confirmed=false}})
                Require(ThreeTalks.Credit(q,p,invalid,true)!=null,"bad receipt");
            Require(JsonSerializer.Serialize(p)==before,"denial mutated");
            var reason=ThreeTalks.Credit(q,p,e,true);
            if(id==66614)
            {
                Require(reason=="unmapped" && JsonSerializer.Serialize(p)==before,"missing scene advanced");
                continue;
            }
            Require(reason==null,"valid contact refused");
            hit.Add(contact.Counter);
            Require(p.Seq==(hit.Count==3?255:s.Sequence),"count");
            var after=JsonSerializer.Serialize(p);
            Require(ThreeTalks.Credit(q,p,e,true)!=null && JsonSerializer.Serialize(p)==after,"duplicate");
            if(hit.Count<3)
            {
                Require(rules.CompleteBlock(log,q,q.ReceiverNpc)=="not-ready","early");
                foreach(var x in s.People) Require(p.Counters.GetValueOrDefault(x.Counter)==(hit.Contains(x.Counter)?1:0),"counter");
                p=JsonSerializer.Deserialize<QuestProgress>(after)!;
                log.Active[id]=p;
            }
            else Require(rules.CompleteBlock(log,q,q.ReceiverNpc)==null && p.Counters.Count==0 && p.Credited==null,"report");
        }
        if(id!=66614) orders++;
    }
    if(id==66614) pending.Add(id);
    if(id is not (66245 or 66433)) continue;
    Operation Op()=>new($"r-{++n}","owner",$"actor-{id}");
    svc.CreateCharacter(Op(),"GLA");
    svc.PriorForReplay(Op(),q.Previous.ToArray());
    Require(svc.QuestAccept(Op(),id,q.IssuerNpc).Entry?.Seq==1,"service acceptance");
    var first=From(id,s.People[0]);
    Require(!svc.ThreeTalksConfirmed(Op(),first).Accepted,"disabled");
    Require(!svc.ThreeTalksConfirmed(Op(),first with {Instance=1},true).Accepted,"wrong placement");
    for(int i=0;i<3;i++)
    {
        var e=From(id,s.People[i]);
        var token=Op();
        var result=svc.ThreeTalksConfirmed(token,e,true);
        Require(result.Accepted && result.Entry?.Seq==(i<2?1:255),"service advance");
        Require(svc.ThreeTalksConfirmed(token,e,true).Entry?.Seq==result.Entry!.Seq,"same receipt");
        Require(!svc.ThreeTalksConfirmed(Op(),e,true).Accepted,"fresh duplicate");
        if(i<2) Require(svc.QuestComplete(Op(),id,q.ReceiverNpc,0).Reason=="not-ready","premature payment");
    }
    Require(svc.GetQuestSnapshot(Op()).Active.Single().Seq==255,"natural report");
    service.Add(id);
}
Require(orders==24 && baseline.Count==5 && pending.SequenceEqual([66614]) && service.Count==2,"coverage");
Console.WriteLine(JsonSerializer.Serialize(new {checks,orders,baseline,pending,service},options));
