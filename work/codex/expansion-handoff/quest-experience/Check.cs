using System.Text.Json;
using QuestExperienceProposal;
using Reimagined.Runs;

var data=JsonSerializer.Deserialize<FixedQuestData>(File.ReadAllBytes(args[0]))!;
var proposal=new FixedQuestExperience(data);
var official=QuestCatalog.Load(args[1]);
var q70058=official.Find(70058) ?? throw new InvalidDataException("Missing 70058");
var baseline=official.QuestExp ?? throw new InvalidDataException("Missing adjacent quest-exp.json");
using var fixtures=JsonDocument.Parse(File.ReadAllBytes(args[2]));
var native=fixtures.RootElement;
if (proposal.Quote(-1,50,20,50,true) is not null || proposal.Quote(70058,50,20,0,true) is not null)
    throw new InvalidDataException("Out-of-scope quote accepted");
int tested=0,baseDiff=0,careerDiff=0;
var diffByVersion=new Dictionary<string,HashSet<int>>();
var example=new List<object>();
foreach(var row in native.EnumerateArray())
{
    int id=row.GetProperty("q").GetInt32(), level=row.GetProperty("l").GetInt32(), factor=row.GetProperty("f").GetInt32();
    int player=row.GetProperty("p").GetInt32(), nativeExp=row.GetProperty("xp").GetInt32();
    var version=row.GetProperty("v").GetString()!;
    long careerUnits=row.GetProperty("units").GetInt64();
    var answer=proposal.Quote(id,level,factor,player,true);
    if(answer!=new ExperienceQuote(nativeExp,careerUnits)) throw new InvalidDataException($"Disagreement on {id} at {player}");
    if(proposal.Quote(id,level,factor,player)!=null || proposal.Quote(id,level+1,factor,player,true)!=null ||
       proposal.Quote(id,level,factor+1,player,true)!=null || proposal.Quote(id,level,factor,101,true)!=null)
        throw new InvalidDataException("Unchecked input");
    long oldBase=baseline.Original(factor,level);
    long oldCareer=baseline.Career(factor,level,player,RunService.CareerExperienceToNext(player));
    if(!diffByVersion.ContainsKey(version)) diffByVersion[version]=new();
    if(oldBase!=nativeExp){baseDiff++;diffByVersion[version].Add(id);}
    if(oldCareer!=careerUnits) careerDiff++;
    if(id==70058)
    {
        if(q70058.Level!=level || q70058.Rewards.ExpFactor!=factor || nativeExp!=2340) throw new InvalidDataException("70058 load mismatch");
        example.Add(new {playerLevel=player,baseExperience=nativeExp,oldCareerUnits=oldCareer,nativeCurveCareerUnits=careerUnits});
    }
    tested++;
}
Console.WriteLine(JsonSerializer.Serialize(new {tested,baseDiff,careerDiff,baseDiffQuestsByVersion=diffByVersion.ToDictionary(x=>x.Key,x=>x.Value.Count),example}));
