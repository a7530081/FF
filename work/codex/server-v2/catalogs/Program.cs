using Reimagined.Runs;
using System.Text.Json;

try
{
    var root=args[0];
    var temp=args[1];
    var shipped=QuestCatalog.Load(Path.Combine(root,"data/original-client/quests/playable.json"));
    var proposed=QuestCatalog.Load(Path.Combine(temp,"proposals.json"));
    var newIds=proposed.Quests.Keys;
    if(newIds.Count()!=737 || newIds.Intersect(shipped.Quests.Keys).Any())
        throw new InvalidDataException("Unexpected count or overlap with production");
    var result=new List<object>();
    var rules=new QuestRules(proposed);
    foreach(var tag in new[]{"hw","sb","shb","ew","dt"})
    {
        var dir=Path.Combine(temp,tag);
        var catalog=DutyCatalog.Load(dir);
        using var index=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"index.json")));
        int absent=0;
        var expected=new HashSet<int>();
        foreach(var row in index.RootElement.GetProperty("duties").EnumerateArray())
        {
            var id=row.GetProperty("id").GetInt32();
            if(!expected.Add(id) || !catalog.Duties.TryGetValue(id,out var def) ||
               def.Territory!=row.GetProperty("zone").GetInt32()) throw new InvalidDataException($"{tag} CFC {id}");
            if(row.GetProperty("nullMarker").GetBoolean())
            {
                if(def.Entrance!=null) throw new InvalidDataException($"Unexpected entrance {id}");
                absent++;
            }
        }
        if(!expected.SetEquals(catalog.Duties.Keys)) throw new InvalidDataException(tag+" extra duties");
        using var route=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"work/codex",tag+"-base/routes/main.json")));
        int count=0, prerequisiteChecks=0, blockedByCapability=0;
        var unsupported=new SortedDictionary<int,string[]>();
        var endChapter=new List<object>();
        foreach(var step in route.RootElement.EnumerateArray())
        {
            int id=step.GetProperty("id").GetInt32();
            var quest=proposed.Find(id) ?? throw new InvalidDataException($"Missing {id}");
            var req=step.GetProperty("previous").EnumerateArray()
                .Select(p=>p.ValueKind==JsonValueKind.Object?p.GetProperty("id").GetInt32():p.GetInt32());
            if(!quest.Previous.Order().SequenceEqual(req.Order())) throw new InvalidDataException($"Prerequisites {id}");
            count++;
            var missing=quest.Capabilities.Except(QuestCatalog.FrontServedCapabilities).Order().ToArray();
            if(missing.Length>0) unsupported.Add(id,missing);
            var unserved=quest.Capabilities.Where(cap=>!proposed.ServedFor(quest,cap)).Order().ToArray();
            if(unserved.Length>0) blockedByCapability++;
            var log=new ClientQuestLog();
            var previous=req.ToArray();
            var join=step.GetProperty("previousJoin");
            bool any=join.ValueKind switch
            {
                JsonValueKind.Number when tag=="hw" && join.GetInt32()==1 => false,
                JsonValueKind.String when join.GetString()=="all" => false,
                JsonValueKind.String when join.GetString()=="any" => true,
                _ => throw new InvalidDataException($"Unknown join at {id}")
            };
            if(previous.Length>1 && (quest.PreviousJoin=="any")!=any)
                throw new InvalidDataException($"Join {id}");
            void Check(string? reason)
            {
                var actual=rules.AcceptBlock(log,quest,"PLD",100,1);
                if(actual!=reason) throw new InvalidDataException($"Quest {id} expected {reason}, got {actual}");
                prerequisiteChecks++;
            }
            Check(previous.Length>0?"prerequisite":null);
            log.Completed.UnionWith(previous);
            Check(null);
            foreach(var prior in previous)
            {
                log.Completed.Remove(prior);
                Check(any && previous.Length>1?null:"prerequisite");
                log.Completed.Add(prior);
            }
            if(tag=="dt" && step.GetProperty("version").GetInt32()==730)
                endChapter.Add(new {id,previous,missing,unserved});
        }
        if(tag=="dt" && endChapter.Count!=10) throw new InvalidDataException("7.3 scope");
        result.Add(new {tag,quests=count,prerequisiteChecks,blockedByCapability,unsupported=unsupported.Count,
            missingByQuest=unsupported,endChapter,duties=expected.Count,nullMarkers=absent});
    }
    Console.WriteLine(JsonSerializer.Serialize(result));
}
catch(Exception ex)
{
    Console.Error.WriteLine(ex);
    Environment.ExitCode=1;
}
