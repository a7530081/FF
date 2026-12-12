using System.Text.Json;
using Reimagined.Runs;

var catalog = QuestCatalog.Load(args[0]);
var stages = catalog.Quests.Values.OrderBy(q => q.Id).SelectMany(q =>
    q.Steps.OrderBy(s => s.Seq).Select(s => new { quest = q.Id, sequence = s.Seq, type = s.Type }));
var inputs = JsonSerializer.Deserialize<int[][]>(File.ReadAllBytes(args[1]))!;
var locations = new List<object>();
foreach (var v in inputs)
{
    var (quest, seq, obj, zone, placement, emote, bit) = (v[0],v[1],v[2],v[3],v[4],v[5],v[6]);
    var log = new ClientQuestLog();
    log.Active[quest] = new QuestProgress { Seq = seq, Slot = 0 };
    var actor = new Career { CharacterId = "source", ClientQuests = log };
    bool Allows(int p, bool on) => JobLocationGate.Allows(catalog,actor,"source",quest,seq,zone,177,obj,p,emote,
        (who,q,s,b) => who=="source" && q==quest && s==seq && b==bit ? false : null, on);
    if (Allows(placement,false) || Allows(-1,true) || !Allows(placement,true) || log.Active[quest].Seq!=seq)
        throw new InvalidDataException($"location {quest}/{seq}/{obj}");
    locations.Add(new { character="source", attempt="location-run", quest, seq, obj, permitted = true });
}
File.WriteAllText(args[2], JsonSerializer.Serialize(new { stages, locations }));
