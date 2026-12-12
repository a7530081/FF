using System.Text.Json;
using FullNamedExperience;
record Sample(int Id,int Player,int Rank,int XP,int Effective,string[] Branches);
class Program
{
    static void Main(string[] args)
    {
        var data=JsonSerializer.Deserialize<NativeData>(File.ReadAllBytes(args[0]))!;
        var samples=JsonSerializer.Deserialize<Sample[]>(File.ReadAllBytes(args[1]))!;
        var qdata=data.Quests.ToDictionary(x=>x.Id);
        var rules=new NamedPreview(data);
        void Check(bool ok,string msg){if(!ok)throw new Exception(msg);}
        int rejects=0;
        foreach(var s in samples)
        {
            var q=qdata[s.Id];int rank=q.Tribe==0?0:s.Rank;
            var quote=rules.Quote(q.Id,s.Player,q.Tribe,rank,false,false,true);
            Check(quote is not null && quote.Experience==s.XP && quote.EffectiveLevel==s.Effective && quote.Branches.SequenceEqual(s.Branches),$"case {s.Id}/{s.Player}/{s.Rank}: {JsonSerializer.Serialize(quote)} vs {JsonSerializer.Serialize(s)}");
            foreach(var invalid in new[]{
                rules.Quote(q.Id,s.Player,q.Tribe,rank,false,false),rules.Quote(q.Id,s.Player,q.Tribe,rank,true,false,true),
                rules.Quote(q.Id,s.Player,q.Tribe,rank,false,true,true),rules.Quote(q.Id,s.Player,-1,rank,false,false,true),
                rules.Quote(q.Id,0,q.Tribe,rank,false,false,true),rules.Quote(-1,s.Player,q.Tribe,rank,false,false,true)})
                {Check(invalid is null,"scope rejection");rejects++;}
            if(q.Tribe!=0 || (q.Type&8)!=0){Check(rules.Quote(q.Id,61,q.Tribe,rank,false,false,true) is null,"unmeasured dynamic level");rejects++;}
            if(q.Tribe!=0){Check(rules.Quote(q.Id,s.Player,q.Tribe,s.Rank==8?4:8,false,false,true) is null,"mismatched rank");rejects++;}
        }
        var omitted=qdata.Values.Where(q=>q.Factor==0).ToArray();
        foreach(var q in omitted)
            Check(rules.Quote(q.Id,60,q.Tribe,q.Tribe==0?0:4,false,false,true) is null,"zero-factor case");
        Console.WriteLine(JsonSerializer.Serialize(new{named=qdata.Count,quoted=samples.Select(s=>s.Id).Distinct().Count(),zeroFactor=omitted.Length,compared=samples.Length,rejected=rejects,granted=0}));
    }
}
