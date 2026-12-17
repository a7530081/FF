using System.Text.Json;

namespace Reimagined.Server;

// Model selection is an offline operation. Re-evaluate the published prediction
// using the same frozen sample in the host. No direct use of new disk observations,
// no interpolation across party sizes or duty classes, no extrapolation at high levels.
internal static class DutyHealthModel
{
    internal sealed record Sample(int Territory, int Level, int Sync, int Hp, string Source);
    private static int I(JsonElement obj, string key) => obj.GetProperty(key).GetInt32();
    private static string S(JsonElement obj, string key) => obj.GetProperty(key).GetString() ?? "";
    private static void Require(bool ok, string reason)
    {
        if (!ok) throw new InvalidDataException("HP estimate: " + reason);
    }

    internal static int Estimate(IReadOnlyList<Sample> data, int territory, int level, int sync)
    {
        Require(data.Count is >= 5 and <= 256 && data.Select(x=>x.Territory).Distinct().Count()==data.Count &&
            data.Select(x=>x.Source).Distinct().Count()>=3 && territory>0 &&
            data.All(x=>x.Territory!=territory && x.Territory>0 && x.Level>0 && x.Level<=x.Sync &&
                x.Sync<50 && x.Hp>0 && !string.IsNullOrWhiteSpace(x.Source)), "invalid or correlated training duties");
        Require(level<=sync && data.Min(x=>x.Level)<=level && level<=data.Max(x=>x.Level) &&
            data.Min(x=>x.Sync)<=sync && sync<=data.Max(x=>x.Sync), "outside training levels");
        // Each duty contributes a single vote, including those with many placements.
        static int Predict(IEnumerable<Sample> source, int targetLevel)
        {
            var coefficients=source.Select(x=>x.Hp/(double)(x.Level*x.Level)).Order().ToArray();
            int n=coefficients.Length;
            double k=(coefficients[(n-1)/2]+coefficients[n/2])*.5;
            double hp=Math.Round(k*(targetLevel*targetLevel));
            Require(double.IsFinite(hp) && hp>0 && hp<=int.MaxValue,"invalid prediction");
            return (int)hp;
        }
        foreach (bool excludeSource in new[]{false,true})
        {
            double mean=0, interior=0;
            int count=0;
            foreach(var held in data)
            {
                var train=data.Where(x=>x.Territory!=held.Territory && (!excludeSource || x.Source!=held.Source)).ToArray();
                Require(train.Length>=2,"insufficient independent samples");
                double error=Math.Abs(Predict(train,held.Level)/(double)held.Hp-1);
                Require(error<=.30, "excessive individual error");
                mean+=error;
                if (held.Level>=train.Min(x=>x.Level) && held.Level<=train.Max(x=>x.Level) &&
                    held.Sync>=train.Min(x=>x.Sync) && held.Sync<=train.Max(x=>x.Sync))
                {
                    count++;
                    interior+=error;
                }
            }
            Require(count>=2 && mean/data.Count<=.20 && interior/count<=.25, "cross-validation failed");
        }
        return Predict(data,level);
    }

    // This digest pins the reviewed evidence and disposition. It is not a
    // secret. Changing inputs or enabling an estimate requires a new review.
    private const string Reviewed = "D2D91FAA88D20181522F762B9779B51C710CE2287E060AA830206BD2D4127993";
    private static string Line(JsonElement row, string keys)
    {
        var fields = new List<string>();
        foreach (var key in keys.Split(' '))
        {
            var value = row.GetProperty(key);
            if (key is "model" or "role" or "status" or "historicalUrl" or "reworkUrl" or "source" or "publisher")
            {
                var s = value.GetString();
                Require(!string.IsNullOrEmpty(s) && s.All(c=> c <= 127 && c is not ('|' or '\n' or '\r')),
                    "invalid provenance");
                fields.Add(s!);
            }
            else
            {
                long n=value.GetInt64();
                Require(n>0, "invalid model number");
                fields.Add(n.ToString(System.Globalization.CultureInfo.InvariantCulture));
            }
        }
        return string.Join('|', fields);
    }

    internal static bool Validate(JsonElement profile, JsonElement row)
    {
        Require(S(row,"model")==DutyHpReferences.Model, "unreviewed model");
        var model=profile.GetProperty("models").GetProperty(S(row,"model"));
        var lines = new List<string> { Line(row,"model role cfc territory instance base name level sync hp status historicalHp historicalUrl reworkUrl") };
        foreach (var r in model.GetProperty("calibration").EnumerateArray())
        {
            lines.Add(Line(r,"territory instance base name level sync hp source publisher"));
            if (S(r,"publisher")=="layout") continue;
            var refs = profile.GetProperty("rows").EnumerateArray().Where(x =>
                I(x,"territory")==I(r,"territory") && I(x,"instance")==I(r,"instance")).Take(2).ToArray();
            Require(refs.Length==1 && S(refs[0],"role")=="final" && S(refs[0],"source")==S(r,"source") &&
                new[]{"base","name","level","hp"}.All(k=>I(refs[0], k)==I(r,k)), "calibration source drift");
            var src = profile.GetProperty("sources").GetProperty(S(r,"source"));
            Require(Uri.TryCreate(S(src,"url"), UriKind.Absolute, out var url) && url.Scheme=="https" &&
                url.Host==S(r,"publisher"), "calibration publisher drift");
        }
        var bytes=System.Text.Encoding.ASCII.GetBytes(string.Join('\n',lines));
        Require(Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes))==Reviewed,
            "candidate or calibration changed since review");
        Require(!string.IsNullOrWhiteSpace(S(model,"basis")) && S(model,"fit")=="median-hp-per-level-squared" &&
            S(model,"role")=="final" && S(row,"role")==S(model,"role") && S(model,"dutyClass")=="dungeon" &&
            I(model,"players")==4 && I(model,"parties")==1 && I(row,"cfc")>0 &&
            !row.TryGetProperty("phase",out _) && !row.TryGetProperty("source",out _), "unreviewed category");
        var training=model.GetProperty("calibration").EnumerateArray().Select(r=>
            new Sample(I(r,"territory"),I(r,"level"),I(r,"sync"),I(r,"hp"),S(r,"source"))).ToArray();
        Require(model.GetProperty("trainingDuties").EnumerateArray().Select(x=>x.GetInt32()).SequenceEqual(
            training.Select(x=>x.Territory).Order()),"training list changed");
        int hp=Estimate(training,I(row,"territory"),I(row,"level"),I(row,"sync"));
        Require(I(row,"hp")==hp,"stale prediction");
        // The held-out historical value is never a training input.
        return S(row,"status")=="approved" && Math.Abs(hp/(double)I(row,"historicalHp")-1)<=.30;
    }

    // This check uses the target's own local catalog, not a name-only join. A
    // single candidate is still rejected if it differs from the observed base.
    internal static void CheckIdentity(JsonElement row, TerritoryMap map, string dataset, JsonElement ambient)
    {
        int cfc=I(row,"cfc");
        var path=Path.GetFullPath(Path.Combine(Path.GetDirectoryName(dataset)!,"..","..","duties",$"cfc-{cfc}.json"));
        using var doc=JsonDocument.Parse(File.ReadAllBytes(path));
        var root=doc.RootElement;
        var d=root.GetProperty("duty");
        int name=I(row,"name"), basis=I(row,"base");
        Require(I(d,"cfc")==cfc && I(d,"territoryType")==map.TerritoryId && S(d,"bg")==map.BgName &&
            S(d,"dutyClass")=="dungeon" && I(d,"totalPlayers")==4 && I(d,"parties")==1 &&
            I(d,"levelRequired")==I(row,"level") && I(d,"levelSync")==I(row,"sync"),"wrong party, level or map");
        var final=root.GetProperty("bosses").EnumerateArray().Single(b=>S(b,"role")=="final");
        string key=basis.ToString(System.Globalization.CultureInfo.InvariantCulture);
        Require(I(final,"bnpcNameId")==name && final.GetProperty("placementBaseCandidates").EnumerateArray().Single().GetInt32()==basis &&
            final.GetProperty("observedBases").TryGetProperty(key,out var seen) && seen.GetInt32()>0, "ambiguous final");
        var group=ambient.EnumerateArray().Single(g=>I(g.GetProperty("bnpcName").GetProperty("id"),"value")==name);
        var point=group.GetProperty("points").EnumerateArray().Single();
        Require(I(group.GetProperty("bnpcBase"),"value")==basis && I(point,"level")==I(row,"level") &&
            point.GetProperty("instanceId").GetInt64()==row.GetProperty("instance").GetInt64(),"not a unique placement");
    }
}
