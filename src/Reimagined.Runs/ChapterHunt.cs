using System.Numerics;
namespace Reimagined.Runs;

// Internal observations only. This never registers a client-facing kill command.
public sealed record HuntObservation(int Quest,int Seq,int Zone,int Actor,int Site,int Scene,
    bool Finished,bool Dead,bool Owned);
public sealed record HuntContact(int Quest,int Seq,int Zone,int Actor,int Site,int Scene,Vector3 Point);

public sealed partial class RunService
{
    static readonly HuntContact[] ReviewedContacts =
    [
        new(70475,5,1191,2013842,10414162,21,new(-234.18f,11.551f,512.505f)),
        new(70486,2,1192,2013771,10396005,4,new(-270.904f,0f,610.751f)),
        new(69979,2,956,2012212,8950438,12,new(126.384f,-17.53f,-77.062f)),
        new(69979,3,956,2012213,8950439,20,new(218.14f,-25.734f,104.621f)),
        new(68056,5,614,1020230,6844001,21,new(552.148f,23.14f,-690.486f)),
        new(68082,1,620,1022370,6925404,7,new(265.176f,322.835f,746.969f)),
        new(68082,4,620,1020657,6859101,24,new(143.664f,298.437f,399.954f))
    ];
    public static HuntContact? HuntStart(int id,int seq) =>
        ReviewedContacts.SingleOrDefault(x=>x.Quest==id && x.Seq==seq);

    private static readonly (int Quest,int Seq,int Zone,int Base,int Site)[] Targets =
    [
        (70475,5,1191,17703,10506389),(70486,2,1192,17704,10396008),
        (69979,3,956,13983,8950446),
        (68056,6,614,7561,6848182),(68056,6,614,7561,6869167),
        (68082,4,620,7565,7005952),(68082,4,620,7494,7021942),(68082,4,620,7536,7005954)
    ];

    private static readonly Dictionary<(int Quest,int Seq),(int Next,int Item)> HuntDrops=new()
    {
        [(70475,5)]=(255,2003577), [(70486,2)]=(3,2003504)
    };

    public bool ReviewHunt(Operation op,HuntObservation f) =>
        store.Mutate(op,new {kind="chapter-hunt-review",f},state=>
        {
            var c=Own(state,op);
            if(Environment.GetEnvironmentVariable("OF_CHAPTER_HUNT_REVIEW")!="1" ||
                !f.Finished || !f.Owned || QRules().Catalog.Find(f.Quest) is not {} q ||
                BatchProgressBlock(c,q,f.Seq)!=null || BusyForExpansion(state,c) ||
                c.ClientQuests?.Active.GetValueOrDefault(q.Id) is not {} p) return false;
            return ApplyHuntObservation(q,p,f);
        });

    private static bool ApplyHuntObservation(QuestDef q,QuestProgress p,HuntObservation f)
    {
            if(!f.Finished || !f.Owned || q.Id!=f.Quest || p.Seq!=f.Seq || p.BatchVersion!=1 ||
                q.NextSeq(f.Seq)!=(HuntDrops.TryGetValue((f.Quest,f.Seq),out var drop)?drop.Next:f.Seq+1) ||
                drop.Item>0 && (p.WildCredits is {Count:>0} || p.Counters.GetValueOrDefault("UI8BH")!=0))
                return false;

            var start=HuntStart(f.Quest,f.Seq);
            var sites=Targets.Where(t=>t.Quest==f.Quest && t.Seq==f.Seq && t.Zone==f.Zone).ToArray();
            long key=((long)f.Actor<<32)|(uint)f.Site;
            // The contact in a mixed objective is separate from its death credits.
            if(!f.Dead)
            {
                if(start==null || (start.Zone,start.Actor,start.Site,start.Scene)!=(f.Zone,f.Actor,f.Site,f.Scene) ||
                    p.Credited is {Count:>0}) return false;
                if(sites.Length==0) QuestRules.Advance(q,p);
                else (p.Credited??=[]).Add(key);
                return true;
            }
            if(f.Scene!=0 || !sites.Any(t=>t.Base==f.Actor && t.Site==f.Site)) return false;
            if(start!=null && p.Credited?.Contains(((long)start.Actor<<32)|(uint)start.Site)!=true)
                return false;
            var count=sites.Count(t=>p.Credited?.Contains(((long)t.Base<<32)|(uint)t.Site)==true);
            if((p.Credited?.Count??0)!=count+(start==null?0:1) ||
                (f.Quest==68056 && p.Counters.GetValueOrDefault("UI8AL")!=count) ||
                !(p.Credited??=[]).Add(key)) return false;
            if(count+1==sites.Length)
            {
                p.Counters.Remove("UI8AL");
                QuestRules.Advance(q,p);
                if(drop.Item>0)
                {
                    p.WildCredits=new(){[drop.Item]=1};
                    p.Counters["UI8BH"]=1;
                }
            }
            else if(f.Quest==68056) p.Counters["UI8AL"]=count+1;
            return true;
    }
}
