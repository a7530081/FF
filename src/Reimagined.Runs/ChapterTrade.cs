using System.Numerics;
namespace Reimagined.Runs;

// Server observations only. Quest counters are scoped to the active journal entry.
public sealed record ChapterTradeFact(int Quest,int Seq,int Zone,int Actor,int Site,int Scene,
    int Item,int Units,bool Confirmed,int Clip=0);

public sealed partial class RunService
{
    public sealed record TradePoint(int Site,Vector3 Position);
    public static TradePoint? TradeLocation(int id,int actor) => (id,actor) switch
    {
        (68847,1029017) => new(7921732,new(-645f,35.862f,-223.09f)),
        (67150,1011928) => new(5802613,new(73.204f,-49.196f,-139.04f)),
        (67150,1011929) => new(5802616,new(70.848f,-49.241f,-141.558f)),
        (67150,1011930) => new(5802668,new(81.51f,-49.236f,-150.035f)),
        (67150,1011931) => new(5802670,new(56.851f,-49.922f,-135.908f)),
        (70486,1047870) => new(10395786,new(-343.008f,0f,567.254f)),
        (68041,2008245) => new(6862016,new(562.0536f,9.7604f,-297.7882f)),
        (68041,2008246) => new(6862017,new(641.7992f,6.022f,-355.5825f)),
        (68041,2008247) => new(6862019,new(692.5867f,3.513f,-273.892f)),
        (68041,2008248) => new(6862020,new(729.3295f,6.3019f,-355.184f)),
        (70476,2013843) => new(10414157,new(-541.1613f,4.1896f,304.097f)),
        (70476,2013844) => new(10414158,new(-556.9397f,3.6441f,330.6358f)),
        (70476,2013845) => new(10414159,new(-597.9553f,0.6966f,231.1893f)),
        (70476,2013846) => new(10414160,new(-607.7039f,0.6012f,190.37f)),
        (70476,2013847) => new(10414161,new(-516.7261f,4.643f,196.2774f)),
        (68041,1020549) => new(6860161,new(555.963f,10.147f,-266.468f)),
        (70476,1048111) => new(10414152,new(-466.901f,7.973f,313.711f)),
        (70443,1047655) => new(10319508,new(-9.567f,-166.356f,-3.586f)),
        (70443,1047656) => new(10319510,new(-12.619f,-166.21f,-3.281f)),
        (70443,1047659) => new(10319513,new(-8.133f,-166.18f,2.121f)),
        (70443,1047557) => new(10764784,new(-10.971f,-166.4f,-6.18f)),
        (70443,2013653) => new(10319695,new(-2.9887f,-215.0127f,476.0015f)),
        (70443,2013654) => new(10319696,new(-55.8336f,-213.6132f,522.6055f)),
        (70443,2013655) => new(10319697,new(-4.9168f,-213.2051f,543.8925f)),
        (70443,2013672) => new(10764785,new(-147.8447f,-215.0307f,356.0692f)),
        (70443,2013675) => new(10764786,new(-151.9977f,-214.0481f,327.3841f)),
        (70443,1047669) => new(10319573,new(-96.872f,-214.298f,385.302f)),
        (69307,1027226) => new(7788917,new(-61.834f,-17.722f,-266.225f)),
        (69307,2011071) => new(8370621,new(-139.3208f,1.0172f,167.6575f)),
        (69307,2011072) => new(8370622,new(-137.4603f,1.2843f,166.688f)),
        (69307,2011073) => new(8370623,new(-142.2674f,1.068f,173.4052f)),
        (69307,1033805) => new(8370616,new(-141.69f,0.0f,160.602f)),
        (68045,1020687) => new(6864917,new(102.922f,114.905f,70.665f)),
        (68045,1023089) => new(6978363,new(66.182f,114.905f,-8.071f)),
        (68045,2008250) => new(6864895,new(109.575f,-51.2551f,-40.8789f)),
        (68045,2008251) => new(6864896,new(-74.2352f,-57.7859f,59.4644f)),
        (68045,2008252) => new(6864897,new(61.0322f,-72.0953f,11.1453f)),
        (68045,2008253) => new(6864898,new(166.5647f,-62.9026f,27.4854f)),
        (68045,2008254) => new(6864899,new(-78.2025f,-60.0896f,6.5461f)),
        (68045,2008255) => new(6864904,new(134.7413f,-61.671f,-18.7656f)),
        (68045,2008256) => new(6864905,new(-126.2645f,-54.6275f,93.4357f)),
        (68045,2008257) => new(6864906,new(-194.2559f,-57.638f,105.9864f)),
        _ => null
    };

    public bool ChapterTrade(Operation op,ChapterTradeFact f) =>
        store.Mutate(op,new {kind="chapter-trade",f},state=>
        {
            if(Environment.GetEnvironmentVariable("OF_CHAPTER_TRADE")!="1" || !f.Confirmed ||
                TradeLocation(f.Quest,f.Actor) is not {} point || point.Site!=f.Site) return false;
            var c=Own(state,op);
            if(f.Quest==67150 && f.Seq==1)
            {
                // Count only the three mapped ToDo targets. Extra dialogue is not an objective.
                if(f.Zone!=398 || f.Actor is <1011928 or >1011930 ||
                   f.Scene!=f.Actor-1011928+7 || f.Item!=0 || f.Units!=0 || f.Clip!=0 ||
                   QRules().Catalog.Find(f.Quest) is not {} task || task.NextSeq(1)!=2 ||
                   BatchProgressBlock(c,task,1)!=null || BusyForExpansion(state,c)) return false;
                var progress=LogOf(c).Active[f.Quest];
                var count=progress.Credited?.Count??0;
                if(count>=3 || progress.Counters.GetValueOrDefault("UI8AL")!=count ||
                   progress.Credited?.Any(key=>(key>>32) is <1011928 or >1011930 ||
                       TradeLocation(f.Quest,(int)(key>>32))?.Site!=(int)key)==true ||
                   !(progress.Credited??=[]).Add(((long)f.Actor<<32)|(uint)f.Site)) return false;
                if(count<2) progress.Counters["UI8AL"]=count+1;
                else
                {
                    QuestRules.Advance(task,progress);
                    progress.Counters.Remove("UI8AL");
                }
                return true;
            }
            if(f.Quest is 68847 or 67150 or 70486)
            {
                var (area,stage,expected,cut,next)=f.Quest switch
                {
                    68847 => (816,2,2002573,13,255),
                    67150 => (398,4,2001579,27,255),
                    _ => (1192,3,2003504,8,4)
                };
                if(f.Zone!=area || f.Quest==67150 && f.Actor!=1011931 || f.Seq!=stage || f.Item!=expected || f.Units!=1 || f.Scene!=cut ||
                   f.Clip!=0 || QRules().Catalog.Find(f.Quest) is not {} def || def.NextSeq(stage)!=next ||
                   BatchProgressBlock(c,def,stage)!=null || BusyForExpansion(state,c)) return false;
                var current=LogOf(c).Active[f.Quest];
                if(current.WildCredits is not {Count:1} bag || bag.GetValueOrDefault(expected)!=1 ||
                   current.Counters.GetValueOrDefault("UI8BH")!=1) return false;
                QuestRules.Advance(def,current);
                current.WildCredits=null;
                current.Counters.Remove("UI8BH");
                return true;
            }
            var (zone,collect,item,qty,npc,scene)=f.Quest switch
            {
                68045 => (622,3,2002207,8,1020687,24),
                68041 => (622,3,2002203,4,1020549,28),
                70476 => (1191,1,2003578,5,1048111,15),
                69307 => (819,5,2003000,3,1033805,44),
                70443 => (1189,4,2003488,5,1047669,45),
                _ => default
            };
            if(f.Zone!=zone || QRules().Catalog.Find(f.Quest) is not {} q ||
                BatchProgressBlock(c,q,f.Seq)!=null || BusyForExpansion(state,c) ||
                c.ClientQuests?.Active.GetValueOrDefault(q.Id) is not {} p ||
                q.NextSeq(f.Seq)!=(f.Seq==collect+1 && f.Quest is 68045 or 69307 or 70443 ? 255 : f.Seq+1)) return false;
            int held=p.Counters.GetValueOrDefault("UI8BH");
            if(f.Seq<collect)
            {
                int intro=(f.Quest,f.Seq,f.Actor) switch
                {
                    (68045,1,1020687)=>5, (68045,2,1023089)=>6,
                    (68041,2,1020549)=>8, (69307,1,1027226)=>2,
                    (70443,1,1047655)=>9, (70443,1,1047656)=>10,
                    (70443,1,1047659)=>11,(70443,1,1047557)=>12,
                    _=>0
                };
                if(intro==0 || f.Scene!=intro || f.Item!=0 || f.Units!=0 || held!=0 ||
                    f.Clip!=(f.Quest==69307?2316:0)) return false;
                if(f.Quest==70443)
                {
                    if(!(p.Credited??=[]).Add(((long)f.Actor<<32)|(uint)f.Site)) return false;
                    if(p.Credited.Count<4)
                    {
                        p.Counters["UI8AL"]=p.Credited.Count;
                        return true;
                    }
                }
                QuestRules.Advance(q,p);
                p.Counters.Remove("UI8AL");
                return true;
            }
            if(f.Item!=item || f.Clip!=0) return false;
            if(f.Seq==collect && f.Actor>=2000000 && f.Scene==0 && f.Units==1)
            {
                if(held<0 || held>=qty || held!=(p.Credited?.Count??0) ||
                    held!=p.Counters.GetValueOrDefault("UI8AL") ||
                    !(p.Credited??=[]).Add(((long)f.Actor<<32)|(uint)f.Site)) return false;
                held++;
                if(held==qty)
                {
                    QuestRules.Advance(q,p);
                    p.Counters.Remove("UI8AL");
                }
                else p.Counters["UI8AL"]=held;
                p.Counters["UI8BH"]=held;
                return true;
            }
            if(f.Seq!=collect+1 || f.Actor!=npc || f.Scene!=scene || held!=qty || f.Units!=qty)
                return false;
            p.Counters.Remove("UI8BH");
            QuestRules.Advance(q,p);
            return true;
        });
}
