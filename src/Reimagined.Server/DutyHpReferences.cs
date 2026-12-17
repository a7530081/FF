using System.Text.Json;

namespace Reimagined.Server;

// The field level curve is not a duty HP source. Only the labelled, opt-in trial uses
// these community references. A key never crosses maps, an alternate form or a level.
internal sealed class DutyHpReferences
{
    internal const string Switch = "OF_DUTY_HP_REFERENCE";
    internal const string EstimatesSwitch = "OF_DUTY_HP_ESTIMATES";
    internal const string HistoricalSwitch = "OF_DUTY_HP_HISTORICAL";
    internal const string VariantModel = "identical-layout-three-packs-v1";
    internal const string Model = "arr-light-final-l2-v1";
    internal const string Rule = "duty-hp-reference-v1";
    internal const string FileName = "duty-hp-reference.json";
    internal sealed record Entry(int Base, int Name, int Level, int Hp, string Source, bool Estimated = false, bool Historical = false);
    private readonly Dictionary<long, Entry> rows = new();
    private readonly HashSet<long> held = new();

    // An unresolved placement is not a weak reference. Keep it out of every
    // opt-in layer, even if it is also copied into an active list by mistake.
    private long AvailableSite(JsonElement row)
    {
        long site=row.GetProperty("instance").GetInt64();
        if (site<=0 || held.Contains(site)) throw new InvalidDataException($"invalid or held HP placement {site}");
        return site;
    }

    internal static DutyHpReferences? Load(TerritoryMap map, string dataset, JsonElement datasetRoot, List<string> issues,
        IReadOnlyDictionary<long,int>? verifiedLayout = null)
    {
        if (map.Kind != "instance" || Environment.GetEnvironmentVariable(Switch) != "1") return null;
        var path = Path.Combine(Path.GetDirectoryName(dataset) ?? "", FileName);
        if (!File.Exists(path)) return null;
        try
        {
            if (datasetRoot.GetProperty("territory").GetProperty("bg").GetString() != map.BgName)
                throw new InvalidDataException("dataset/map background mismatch");
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            var profile=doc.RootElement;
            var sources = Parse(profile, map.TerritoryId);
            if (Environment.GetEnvironmentVariable(EstimatesSwitch) == "1" &&
                profile.TryGetProperty("modelRows",out var rows))
            {
                try
                {
                    bool any = false;
                    foreach (var row in rows.EnumerateArray())
                    {
                        if (row.GetProperty("territory").GetInt32() != map.TerritoryId ||
                            sources.rows.ContainsKey(row.GetProperty("instance").GetInt64())) continue;
                        DutyHealthModel.CheckIdentity(row, map, dataset, datasetRoot.GetProperty("ambient"));
                        any=true;
                    }
                    if (any) sources=Parse(profile,map.TerritoryId,true);
                }
                catch (Exception ex) when (BadProfile(ex))
                {
                    issues.Add($"{Rule} estimates disabled for {map.TerritoryId}: {ex.Message}");
                }
            }
            if (Environment.GetEnvironmentVariable(EstimatesSwitch)=="1")
            {
                try { sources.AddVariants(profile,map.TerritoryId,datasetRoot,verifiedLayout); }
                catch (Exception ex) when (BadProfile(ex))
                {
                    issues.Add($"{Rule} variant estimates disabled for {map.TerritoryId}: {ex.Message}");
                }
            }
            if (Environment.GetEnvironmentVariable(HistoricalSwitch)=="1" &&
                profile.TryGetProperty("historicalRows",out var history))
            {
                try
                {
                    var first=history.EnumerateArray().FirstOrDefault(r=>r.GetProperty("territory").GetInt32()==map.TerritoryId);
                    if (first.ValueKind!=JsonValueKind.Undefined)
                    {
                        int cfc=profile.GetProperty("historicalSources").GetProperty(first.GetProperty("source").GetString()!)
                            .GetProperty("cfc").GetInt32();
                        var file=Path.GetFullPath(Path.Combine(Path.GetDirectoryName(dataset)!,"..","..","duties",$"cfc-{cfc}.json"));
                        using var catalog=JsonDocument.Parse(File.ReadAllBytes(file));
                        if (catalog.RootElement.GetProperty("duty").GetProperty("bg").GetString()!=map.BgName)
                            throw new InvalidDataException("historical background mismatch");
                        sources.AddHistorical(profile,map.TerritoryId,catalog.RootElement,datasetRoot.GetProperty("ambient"));
                    }
                }
                catch (Exception ex) when (BadProfile(ex))
                {
                    issues.Add($"{Rule} historical comparison disabled for {map.TerritoryId}: {ex.Message}");
                }
            }
            if (Environment.GetEnvironmentVariable(EstimatesSwitch)=="1")
            {
                try
                {
                    var dir=Path.GetDirectoryName(dataset) ?? "";
                    var file=Path.Combine(dir,DutyHpCohorts.FileName);
                    if (File.Exists(file) && DutyHpCohorts.Read(File.ReadAllBytes(file),map.TerritoryId) is { } area)
                    {
                        int cfc=area.GetProperty("cfc").GetInt32();
                        var catalogPath=Path.GetFullPath(Path.Combine(dir,"..","..","duties",$"cfc-{cfc}.json"));
                        using var catalog=JsonDocument.Parse(File.ReadAllBytes(catalogPath));
                        var pending=DutyHpCohorts.Parse(area,catalog.RootElement,datasetRoot);
                        // No partial application. A new source or a hold requires a
                        // fresh review, even when it happens to predict the same HP.
                        foreach (long site in pending.Keys)
                            if (sources.held.Contains(site) || sources.rows.ContainsKey(site) ||
                                verifiedLayout?.ContainsKey(site)==true)
                                throw new InvalidDataException($"competing or held HP placement {site}");
                        foreach (var (site,entry) in pending) sources.rows.Add(site,entry);
                    }
                }
                catch (Exception ex) when (BadProfile(ex))
                {
                    issues.Add($"{Rule} cohort estimates disabled for {map.TerritoryId}: {ex.Message}");
                }
            }
            return sources;
        }
        catch (Exception ex) when (BadProfile(ex))
        {
            issues.Add($"{Rule} disabled for {map.TerritoryId}: {ex.Message}");
            return null;
        }
    }

    private static bool BadProfile(Exception ex) => ex is JsonException or IOException or InvalidDataException
        or KeyNotFoundException or InvalidOperationException or FormatException or UnauthorizedAccessException
        or ArgumentException or OverflowException;

    internal static DutyHpReferences Parse(JsonElement doc, int territory, bool estimates = false)
    {
        if (doc.GetProperty("schema").GetString() != Rule) throw new InvalidDataException("unknown HP reference schema");
        var references = new DutyHpReferences();
        if (doc.TryGetProperty("heldRows",out var holds))
            foreach (var row in holds.EnumerateArray())
            {
                int region=row.GetProperty("territory").GetInt32();
                if (region<=0) throw new InvalidDataException("invalid HP hold territory");
                if (region!=territory) continue;
                long site=row.GetProperty("instance").GetInt64();
                if (site<=0 || !references.held.Add(site))
                    throw new InvalidDataException($"invalid or duplicate HP hold {region}/{site}");
            }
        var sources = doc.GetProperty("sources");
        foreach (var row in doc.GetProperty("rows").EnumerateArray())
        {
            if (row.GetProperty("territory").GetInt32() != territory) continue;
            var instance = references.AvailableSite(row);
            var entry = new Entry(row.GetProperty("base").GetInt32(), row.GetProperty("name").GetInt32(),
                row.GetProperty("level").GetInt32(), row.GetProperty("hp").GetInt32(), row.GetProperty("source").GetString() ?? "");
            if (instance <= 0 || entry is { Base: <= 0 } or { Name: <= 0 } or { Level: <= 0 } or { Hp: <= 0 } ||
                string.IsNullOrWhiteSpace(entry.Source) || !sources.TryGetProperty(entry.Source, out var source) ||
                string.IsNullOrWhiteSpace(source.GetProperty("basis").GetString()) ||
                !references.rows.TryAdd(instance, entry))
                throw new InvalidDataException($"bad or duplicate HP reference {territory}/{instance}");
        }
        if (!estimates || !doc.TryGetProperty("modelRows", out var modelRows)) return references;
        // Keep estimates separate from externally sourced references. This opt-in
        // never extrapolates from the level of an arbitrary live monster. Validate
        // the reviewed single-form final even if the profile was hand-edited.
        var seen = new HashSet<long>();
        foreach (var row in modelRows.EnumerateArray())
        {
            if (row.GetProperty("territory").GetInt32() != territory) continue;
            var instance = references.AvailableSite(row);
            var model = row.GetProperty("model").GetString() ?? "";
            var entry = new Entry(row.GetProperty("base").GetInt32(), row.GetProperty("name").GetInt32(),
                row.GetProperty("level").GetInt32(), row.GetProperty("hp").GetInt32(), model, true);
            if (!seen.Add(instance)) throw new InvalidDataException($"duplicate estimate {territory}/{instance}");
            if (references.rows.ContainsKey(instance)) continue; // a source-backed reference always wins
            if (instance <= 0 || entry.Base <= 0 || entry.Name <= 0 || string.IsNullOrWhiteSpace(model))
                throw new InvalidDataException($"invalid estimate {territory}/{instance}");
            if (!DutyHealthModel.Validate(doc, row)) continue;
            references.rows.Add(instance, entry);
        }
        return references;
    }

    private void AddVariants(JsonElement profile, int territory, JsonElement dataset, IReadOnlyDictionary<long,int>? layout)
    {
        if (!profile.TryGetProperty("variantRows",out var rows)) return;
        var pending=new Dictionary<long,Entry>();
        foreach (var row in rows.EnumerateArray())
        {
            if (row.GetProperty("territory").GetInt32()!=territory) continue;
            long instance=AvailableSite(row);
            if (this.rows.TryGetValue(instance,out var known) && !known.Estimated) continue;
            if (known!=null || layout==null) throw new InvalidDataException("missing layout or competing estimate");
            int value=DutyVariantHealth.Validate(row,dataset,layout);
            var entry=new Entry(row.GetProperty("base").GetInt32(),row.GetProperty("name").GetInt32(),
                row.GetProperty("level").GetInt32(),value,VariantModel,true);
            if (!pending.TryAdd(instance, entry)) throw new InvalidDataException("duplicate variant estimate");
        }
        foreach(var (instance,entry) in pending) this.rows.Add(instance,entry);
    }

    // The pre-rework comparison has its own opt-in and is not training data.
    // Validate the whole territory first. Direct observations and current
    // references always take precedence; a legacy body never becomes a modern one.
    internal void AddHistorical(JsonElement profile, int territory, JsonElement catalog, JsonElement ambient)
    {
        var pending = new Dictionary<long, Entry>();
        foreach (var row in profile.GetProperty("historicalRows").EnumerateArray())
        {
            if (row.GetProperty("territory").GetInt32()!=territory) continue;
            long instance=AvailableSite(row);
            var entry=new Entry(row.GetProperty("base").GetInt32(),row.GetProperty("name").GetInt32(),
                row.GetProperty("level").GetInt32(),row.GetProperty("hp").GetInt32(),
                row.GetProperty("source").GetString() ?? "",Historical:true);
            var source=profile.GetProperty("historicalSources").GetProperty(entry.Source);
            var duty=catalog.GetProperty("duty");
            if (instance<=0 || entry is { Base: <= 0 } or { Name: <= 0 } or { Level: <= 0 } or { Hp: <= 0 } ||
                string.IsNullOrWhiteSpace(source.GetProperty("basis").GetString()) ||
                source.GetProperty("url").GetString()?.StartsWith("https://",StringComparison.Ordinal)!=true ||
                duty.GetProperty("territoryType").GetInt32()!=territory ||
                duty.GetProperty("cfc").GetInt32()!=source.GetProperty("cfc").GetInt32() ||
                duty.GetProperty("totalPlayers").GetInt32()!=4 || duty.GetProperty("parties").GetInt32()!=1 ||
                duty.GetProperty("dutyClass").GetString()!="dungeon" || duty.GetProperty("levelRequired").GetInt32()!=entry.Level ||
                duty.GetProperty("levelSync").GetInt32()!=source.GetProperty("sync").GetInt32() ||
                row.GetProperty("role").GetString() is not ("mid" or "final") || !pending.TryAdd(instance,entry))
                throw new InvalidDataException("invalid historical comparison");
            var group=ambient.EnumerateArray().Single(g => g.GetProperty("bnpcName").GetProperty("id")
                .GetProperty("value").GetInt32()==entry.Name);
            var point=group.GetProperty("points").EnumerateArray().Single();
            if (group.GetProperty("bnpcBase").GetProperty("value").GetInt32()!=entry.Base ||
                point.GetProperty("level").GetInt32()!=entry.Level || point.GetProperty("instanceId").GetInt64()!=instance)
                throw new InvalidDataException("ambiguous historical placement");
        }
        foreach (var (site,entry) in pending)
            if (!rows.TryGetValue(site,out var old) || old.Estimated) rows[site]=entry;
    }

    internal Entry? Find(long instance, int baseId, int nameId, int level, List<string> issues)
    {
        if (!rows.TryGetValue(instance, out var row)) return null;
        if ((baseId, nameId, level) == (row.Base, row.Name, row.Level)) return row;
        issues.Add($"{Rule} ignored mismatched identity at {instance}");
        return null;
    }

    internal static int Scale(int hp, double scale)
    {
        var value = Math.Round(hp * scale);
        return !double.IsFinite(value) || value > int.MaxValue || scale <= 0 ? hp : Math.Max(1, (int)value);
    }
}
