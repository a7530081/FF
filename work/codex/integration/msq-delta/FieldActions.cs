using System.Text.Json;

internal static partial class Probe
{
    sealed partial class Session
    {
        public int AuditActions(string stage)
        {
            using var file=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(Root,"data/original-client/ambient-expansion.json")));
            var checks=new List<object>();
            var zones=new HashSet<int>();
            int added=0, kept=0, specials=0, placements=0;
            foreach(var g in file.RootElement.GetProperty("actions").EnumerateArray())
            {
                int zone=g.GetProperty("zone").GetInt32(), basis=g.GetProperty("baseId").GetInt32(),
                    name=g.GetProperty("nameId").GetInt32(), level=g.GetProperty("level").GetInt32();
                zones.Add(zone);
                var sites=fields.Territories[zone].Spawns.Where(s=>s.BNpcBaseId==basis && s.BNpcNameId==name &&
                    s.Level==level && s.StatSource.Contains("estimated senses")).ToArray();
                string key=$"{zone}/{basis}/{name}/{level}";
                var expected=g.GetProperty("actions").EnumerateArray().ToArray();
                int[] ids=expected.Select(a=>a.GetProperty("actionId").GetInt32()).ToArray();
                Require(sites.Length>0 && ids.Length>0,"no matching sites or action "+key);
                int merged=0;
                foreach(var s in sites)
                {
                    bool overlay=s.Template.SourceReference?.Contains("expansion R10 observation")==true;
                    foreach(var a in expected)
                    {
                        int id=a.GetProperty("actionId").GetInt32();
                        var skill=s.Template.Attacks!.SingleOrDefault(r=>r.ActionId==id);
                        Require(skill!=null,$"missing action {key} {s.Id} {id}");
                        if(!overlay) continue; // a catalog kit wins over a partial observation
                        string shape=a.GetProperty("shape").GetString()!;
                        double cast=a.GetProperty("cast").GetDouble();
                        Require(skill!.Shape==shape && skill.IsAuto==a.GetProperty("isAuto").GetBoolean() &&
                            skill.TelegraphSeconds==Math.Max(0.01,cast) && skill.DamagePercent>0 &&
                            skill.AvoidableGroundWarning==(cast>0 && shape!="single") &&
                            skill.Radius==a.GetProperty("radius").GetDouble()+(shape=="cone"?1:0) &&
                            (shape!="cone" || skill.AngleDegrees==a.GetProperty("angle").GetDouble()),
                            $"skill shape {key} {s.Id} {id}");
                    }
                    if(overlay) merged++;
                }
                placements+=sites.Length;
                added+=merged;
                kept+=sites.Length-merged;
                if(expected.Any(a=>!a.GetProperty("isAuto").GetBoolean())) specials+=merged;
                checks.Add(new{zone,basis,name,level,ids,sites=sites.Length,merged});
                Console.WriteLine($"ACTIONS {key} {merged}/{sites.Length}");
            }
            Require(added>0 && kept>0 && specials>0,"lost overlay, existing skill precedence or non-auto skills");
            CheckModules(stage);
            WriteNew("ambient-actions.json",new{schema=1,stage,release,modules,catalogHash,profileHash,liveClient=false,
                zones=zones.Count,groups=checks.Count,placements,added,kept,specials,checks});
            Progress.WriteLine($"FieldActions maps={zones.Count} groups={checks.Count} matched={placements} new={added} retained={kept} special={specials}");
            return 0;
        }
    }

    static int FieldActions(string stage)
    {
        using var session=new Session();
        return session.AuditActions(stage);
    }
}
