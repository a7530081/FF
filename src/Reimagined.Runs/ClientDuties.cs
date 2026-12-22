using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E16 merge of work/lane-duty (PATCH.md section 2), opt-in through the host (OF_DUTY=1). Instanced duties of the original-client route:
/// catalogue of data/original-client/duties/cfc-N.json (names verbatim from the TC sheets, built by work/lane-duty/tools/build_duties.py)
/// and a pure session state machine (no persistence, no sockets). ENGINEERING ONLY: nothing here ran in the client.
/// Phases: Registered -> (Commence) -> Entered -> (bosses down) -> Cleared -> (coffers) -> Left. Every refusal is a result, never an exception.
/// implementation_choice (no source, PATCH.md 7): the queue pops at once; the party is filled with recruited AI members by the sheet's
/// ContentMemberType totals (4: 1 tank / 1 healer / 2 damage; 8: 2/2/4); instance ids count from 1; coffers award one item of the observed
/// pool (item ids only, no rates: the first id not yet given, deterministic); the clear pays the sheet's InstanceClearGil (column meaning INFERRED).
/// </summary>
public sealed record DutyBoss(string Role, int BNpcNameId, string Name)
{
    public (long Instance,int Base)? RequiredSpawn { get; init; }
}
public sealed record DutyTargetObservation(long Placement, int BaseId, int NameId, float X, float Y, float Z);
public sealed record DutyCoffer(int TreasureRow, double[] Position, IReadOnlyList<int> ItemIds);
public sealed record DutyDef(int Cfc, string Name, int Territory, int TotalPlayers, int LevelRequired, int LevelSync, int TimeLimitMin, int UnlockQuest,
    IReadOnlyList<DutyBoss> Bosses, IReadOnlyList<DutyCoffer> Coffers, double[]? Entrance, double[]? Exit, long ClearGil)
{
    public int InstanceContentRow { get; init; }
    public DutyTargetObservation? ThunderObservation { get; internal init; }
    public DutyTargetObservation? ThunderCombat { get; internal init; }
    public DutyTargetObservation? MoogleCombat { get; internal init; }
    public DutyTargetObservation? LeviathanCombat { get; internal init; }
    public DutyTargetObservation? LeviathanTail { get; internal init; }
    // A map-backed target restricts combat credit without activating any optional
    // story route, station registration, extra reward or quest-specific receipt.
    public bool FieldFinalOnly { get; internal init; }
}

public sealed partial class DutyCatalog
{
    public IReadOnlyDictionary<int, DutyDef> Duties { get; }
    private DutyCatalog(Dictionary<int, DutyDef> d) => Duties = d;

    public static DutyCatalog Load(string dir) => Load(dir,false);

    // Trial only. The TC duty has no final-boss link. Require a unique ranked placement
    // whose observed model matches the sheet. Never select by name or file order alone.
    public static DutyBoss TitanCandidate(JsonElement data) => RankedCandidate(data,1046,"s1fa",57,1801);

    public static DutyBoss GarudaCandidate(JsonElement data)
    {
        var candidate=RankedCandidate(data,1047,"r1fa",58,1644);
        if (candidate.RequiredSpawn!=(4246177L,239)) throw new InvalidDataException("Garuda placement changed");
        return candidate;
    }

    private static DutyBoss RankedCandidate(JsonElement data,int territory,string bg,int cfc,int nameId)
    {
        var zone=data.GetProperty("territory");
        if(zone.GetProperty("territoryType").GetInt32()!=territory || zone.GetProperty("bg").GetString()!=bg ||
            data.GetProperty("x_arr").GetProperty("contentFinderCondition").GetProperty("contentFinderConditionId").GetInt32()!=cfc)
            throw new InvalidDataException($"CFC {cfc} encounter mismatch");
        var rows=data.GetProperty("ambient").EnumerateArray().ToArray();
        var named=rows.Where(g=>g.GetProperty("bnpcName").GetProperty("id").GetProperty("value").GetInt32()==nameId).ToArray();
        var ranked=named.Where(g=>g.GetProperty("x_arr").GetProperty("bnpcBaseSheet").GetProperty("value").GetProperty("rank").GetInt32()==2).ToArray();
        if (named.Length!=2 || ranked.Length!=1) throw new InvalidDataException($"Ambiguous CFC {cfc} candidate");
        var group=ranked[0];
        var meta=group.GetProperty("x_arr");
        int model=meta.GetProperty("bnpcBaseSheet").GetProperty("value").GetProperty("modelChara").GetInt32();
        int id=group.GetProperty("bnpcBase").GetProperty("value").GetInt32();
        var points=group.GetProperty("points");
        var observations=meta.GetProperty("observedInAku").GetProperty("clusters");
        if (points.GetArrayLength()!=1 || model<=0 || id<=0 || observations.GetArrayLength()==0 ||
            !observations.EnumerateArray().All(o=>o.GetProperty("members").GetInt32()>0 &&
                o.GetProperty("x_arr").GetProperty("modelCharaIdSeen").EnumerateArray().Select(x=>x.GetInt32()).SequenceEqual([model])))
            throw new InvalidDataException($"Unconfirmed CFC {cfc} model or placement");
        long instance=points[0].GetProperty("instanceId").GetInt64();
        if(instance<=0 || rows.Sum(g=>g.GetProperty("points").EnumerateArray().Count(p=>p.GetProperty("instanceId").GetInt64()==instance))!=1)
            throw new InvalidDataException($"Duplicate CFC {cfc} placement");
        return new DutyBoss("final",nameId,group.GetProperty("bnpcName").GetProperty("tcName").GetProperty("value").GetString()!)
            { RequiredSpawn=(instance,id) };
    }

    // Adapted CFC15 trial. The legacy actors share a position, so we use only the rank-2
    // placement and require both mid bosses as well. No native final-death binding is claimed.
    // Keep the rank-zero same-name actors out of the adapted single-boss trials.
    public static HashSet<long> VigilHeld() => [4270034,4240177,4240179,4240180];
    // Adaptation: only the ranked Ifrit is live. Alternate and nail mechanics remain open.
    public static long[] IfritHeld => [4126284,4126281];
    public static HashSet<long> TitanHeld() => [4145900];
    public static HashSet<long> GarudaHeld() => [4246419];
    public const long CastrumAlternate=4249676;
    // Exclude duplicate actors and later duties from the shared legacy w1d5 layout.
    public static HashSet<long> PraetoriumHeld() =>
        [4329522,4329501,4312515,4323731,4334406,4305689,4305719,4305720,4331588];
    // The original rules-only catalogue remains loadable without encounter files.
    // Combat maps must validate their own final even when a quest overlay is off.
    public DutyCatalog BindFieldFinals(string dir, Action<string> diagnostic)
    {
        var updated = Duties.ToDictionary(p => p.Key, p => p.Value);
        foreach (var (cfc, territory, bg) in new[] {
            (1,1039,"f1r1"), (2,1037,"f1d1"), (3,1038,"w1d1"), (4,1036,"s1d1"), (56,1045,"w1fa") })
        {
            if (!updated.TryGetValue(cfc, out var d)) continue;
            try
            {
                var old = d.Bosses.Single(b => b.Role == "final");
                if (old.RequiredSpawn != null) continue; // already verified by the explicit trial
                var final = TrialTargets(dir, cfc, territory, bg).Single();
                if (d.Territory != territory || final.BNpcNameId != old.BNpcNameId ||
                    final.Role != "final" || final.RequiredSpawn == null)
                    throw new InvalidDataException("Mismatched final target");
                updated[cfc] = d with
                {
                    FieldFinalOnly = true,
                    Bosses = d.Bosses.Select(b => b.Role == "final" ? final : b).ToArray()
                };
            }
            catch (Exception e) when (e is InvalidDataException or IOException or InvalidOperationException or
                UnauthorizedAccessException or KeyNotFoundException or JsonException or ArgumentException or
                FormatException or OverflowException)
            {
                // Keep the row visible for diagnostics. The field host rejects an unbound final.
                diagnostic($"Unable to bind final for CFC {cfc}: {e.GetType().Name}");
            }
        }
        return new DutyCatalog(updated);
    }

    private static List<DutyBoss> TrialTargets(string dir,int cfc,int territory,string bg)
    {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"..","spawns","encounters",$"{territory}.json")));
        var data=doc.RootElement;
        if (data.GetProperty("territory").GetProperty("territoryType").GetInt32()!=territory ||
            data.GetProperty("territory").GetProperty("bg").GetString()!=bg ||
            data.GetProperty("x_arr").GetProperty("contentFinderCondition").GetProperty("contentFinderConditionId").GetInt32()!=cfc)
            throw new InvalidDataException($"CFC {cfc} encounter mismatch");
        var rows=data.GetProperty("ambient").EnumerateArray().SelectMany(g=>g.GetProperty("points").EnumerateArray()
            .Select(p=>(Group:g,Point:p))).ToDictionary(x=>x.Point.GetProperty("instanceId").GetInt64());
        DutyBoss Target(long site,int baseId,int nameId,int rank,string layer,string role)
        {
            if (!rows.TryGetValue(site,out var row)) throw new InvalidDataException($"CFC {cfc} placement missing");
            var g=row.Group;
            var name=g.GetProperty("bnpcName");
            var text=name.GetProperty("tcName").GetProperty("value").GetString();
            if (string.IsNullOrWhiteSpace(text) || name.GetProperty("id").GetProperty("value").GetInt32()!=nameId ||
                g.GetProperty("bnpcBase").GetProperty("value").GetInt32()!=baseId ||
                g.GetProperty("x_arr").GetProperty("bnpcBaseSheet").GetProperty("value").GetProperty("rank").GetInt32()!=rank ||
                row.Point.GetProperty("layer").GetString()!=layer)
                throw new InvalidDataException($"CFC {cfc} placement changed: {site}");
            return new DutyBoss(role,nameId,text){RequiredSpawn=(site,baseId)};
        }
        if(cfc==56)
        {
            if (rows.Count!=3) throw new InvalidDataException("CFC 56 roster changed");
            Target(4126284,401,1185,0,"LVD_bnpc_01","alternate");
            Target(4126281,208,1186,0,"LVD_bnpc_01","mechanic");
            return [Target(4126276,207,1185,2,"LVD_bnpc_01","final")];
        }
        if(cfc==1) return [Target(3446839,259,444,2,"LVD_BNPC_boss_01","final")];
        if(cfc==2) return [Target(1332316,76,73,2,"LVD_BNPC_Dungeon_boss","final")];
        // Local legacy encounter roster only. The observed alternate bases are not interchangeable.
        if(cfc==3) return [Target(2790304,112,101,2,"LVD_BNPC_boss_01","final")];
        if(cfc==4) return [Target(3978771,417,1206,2,"LVD_bnpc_00","final")];
        if(cfc==6) return [Target(3632938,255,422,2,"LVD_BNPC_BossBattle","final")];
        if(cfc==8) return [Target(3977791,428,1279,2,"LVD_BNPC_02","final")];
        if(cfc==11) return [Target(4001014,1455,1680,2,"LVD_boss","final")];
        if(cfc==830)
            return [Target(4305689,1974,2137,2,"LVD_bnpc_boss_01","phase"),
                    Target(4305719,1975,2137,2,"LVD_bnpc_boss_02","final")];
        if(cfc==16)
        {
            const string layer="LVD_bnpc_mboss_01";
            // 4304853 lies within 10 cm from remake PopRange 9058472. The two other Gaius
            // bodies are rank 0. This is an adapted objective set, not a native script.
            return [Target(4304853,1972,2134,6,layer,"mid"),
                    Target(4305469,1437,2135,2,layer,"mid"),
                    Target(4305650,1441,2136,2,layer,"final")];
        }
        _=Target(CastrumAlternate,2027,2118,6,"LVD_bnpc_boss","alternate");
        return [Target(4248226,1882,557,6,"LVD_bnpc_mboss_02","mid"),
                Target(4248840,1883,2116,6,"LVD_bnpc_mboss_03","mid"),
                Target(4302710,1438,2118,2,"LVD_bnpc_boss","final")];
    }

    // CFC 77 has one legacy placement corroborated by four territory-specific observations.
    // This is a location to check, not a native spawn or a boss death -> victory binding.
    private static DutyTargetObservation ThunderTarget(string dir, JsonElement row, DutyDef duty)
    {
        var source = row.GetProperty("duty");
        var roles = source.GetProperty("rolesPerPartySheet");
        if (duty is not { Cfc:77, Territory:374, InstanceContentRow:20022, UnlockQuest:69421,
                LevelRequired:50, LevelSync:50, TimeLimitMin:60, TotalPlayers:8, Bosses:[], Coffers:[],
                Entrance:[5.0262,74.9947,16.0393], Exit:[0,75,-7.672] } ||
            source.GetProperty("bg").GetString() != "f1fb" || source.GetProperty("parties").GetInt32() != 1 ||
            new[]{"tank","healer","melee","ranged"}.Any(key => roles.GetProperty(key).GetInt32() != 2) ||
            row.GetProperty("entrance").GetProperty("marker").GetProperty("instanceId").GetInt64() != 4712006 ||
            row.GetProperty("exit").GetProperty("observedExitObjects")[0].GetProperty("eobjBase").GetInt32() != 2000139)
            throw new InvalidDataException("CFC 77 duty or entrance changed");

        using var binding = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"blk-duty-bosses","boss-77.json")));
        var record = binding.RootElement;
        var boss = record.GetProperty("bosses").EnumerateArray().Single();
        var body = boss.GetProperty("creditBases").EnumerateArray().Single();
        var point = boss.GetProperty("legacyLayoutRows").EnumerateArray().Single();
        var observation = row.GetProperty("observedOnlyNames").EnumerateArray().Single(o =>
            o.GetProperty("bnpcNameId").GetInt32() == 2832 && o.GetProperty("bnpcBase").GetInt32() == 2987);
        var position = point.GetProperty("position").EnumerateArray().Select(n => n.GetSingle()).ToArray();
        var center = observation.GetProperty("centroid").EnumerateArray().Select(n => n.GetSingle()).ToArray();
        if (record.GetProperty("cfc").GetInt32() != 77 || record.GetProperty("territoryType").GetInt32() != 374 ||
            record.GetProperty("instanceContentRow").GetInt32() != 20022 ||
            record.GetProperty("clear").GetProperty("trigger").GetString() != "OPEN" ||
            record.GetProperty("clear").GetProperty("finalDeathBinding").ValueKind != JsonValueKind.Null ||
            boss.GetProperty("role").GetString() != "final" || boss.GetProperty("bnpcNameId").GetInt32() != 2832 ||
            body.GetProperty("bnpcBase").GetInt32() != 2987 || body.GetProperty("modelChara").GetInt32() != 345 ||
            body.GetProperty("rank").GetInt32() != 2 || !body.GetProperty("observedInTerritory").GetBoolean() ||
            point.GetProperty("layoutInstanceId").GetInt64() != 4712010 ||
            point.GetProperty("zoneCode").GetString() != "f1fb" || point.GetProperty("group").GetString() != "LVD_bnpc_01" ||
            point.GetProperty("bnpcBase").GetInt32() != 2987 || point.GetProperty("bnpcNameId").GetInt32() != 2832 ||
            !point.GetProperty("twTerritoryCandidates").EnumerateArray().Select(n => n.GetInt32()).SequenceEqual([374]) ||
            observation.GetProperty("rows").GetInt32() != 4 || position is not [0,75.08f,0] ||
            center.Length != 3 || !center.Zip(position).All(t => Math.Abs(t.First-t.Second) < .02f))
            throw new InvalidDataException("CFC 77 target evidence changed");
        return new(4712010,2987,2832,position[0],position[1],position[2]);
    }

    public static DutyCatalog Load(string dir, bool manorTrial, bool brayTrial=false, DutyBoss? titanTrial=null, bool vigilTrial=false, DutyBoss? garudaTrial=null, bool castrumTrial=false, bool praetoriumTrial=false, bool ultimaTrial=false, bool sastashaTrial=false, bool tamTaraTrial=false, bool copperbellTrial=false, bool ifritTrial=false, bool totoTrial=false, bool snowTrial=false, bool iceTrial=false, bool towerTrial=false, bool riftTrial=false, bool thunderTrial=false, bool thunderCombat=false, bool moogleCombat=false, bool leviathanCombat=false)
    {
        if (thunderTrial && thunderCombat) throw new InvalidDataException("CFC 77 observation and combat are mutually exclusive");
        var res = new Dictionary<int, DutyDef>();
        using var index = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir, "index.json")));
        var files = index.RootElement.GetProperty("duties").EnumerateArray().Select(e=>e.GetProperty("file").GetString()!).ToList();
        if (leviathanCombat && !files.Contains("cfc-72.json")) files.Add("cfc-72.json");
        if (moogleCombat && !files.Contains("cfc-66.json")) throw new InvalidDataException("CFC 66 missing in duty index");
        if (totoTrial && !files.Contains("cfc-1.json")) throw new InvalidDataException("CFC 1 missing in duty index");
        if (ifritTrial && !files.Contains("cfc-56.json")) throw new InvalidDataException("CFC 56 missing in duty index");
        if (copperbellTrial && !files.Contains("cfc-3.json")) throw new InvalidDataException("CFC 3 missing in duty index");
        if (tamTaraTrial && !files.Contains("cfc-2.json")) throw new InvalidDataException("CFC 2 missing in duty index");
        if (ultimaTrial && !files.Contains("cfc-830.json")) files.Add("cfc-830.json");
        if (praetoriumTrial && !files.Contains("cfc-16.json")) files.Add("cfc-16.json");
        if (castrumTrial && !files.Contains("cfc-15.json")) files.Add("cfc-15.json");
        if (manorTrial && !files.Contains("cfc-6.json")) files.Add("cfc-6.json");
        if (titanTrial!=null && !files.Contains("cfc-57.json")) files.Add("cfc-57.json");
        if (garudaTrial!=null && !files.Contains("cfc-58.json")) files.Add("cfc-58.json");
        if (vigilTrial && !files.Contains("cfc-11.json")) files.Add("cfc-11.json");
        if (brayTrial && !files.Contains("cfc-8.json")) files.Add("cfc-8.json");
        // The CFC 77 local combat route requires an authoritative field death.
        // Other trial modes remain offline and require a separate trusted result.
        if ((thunderTrial || thunderCombat) && !files.Contains("cfc-77.json")) files.Add("cfc-77.json");
        if (riftTrial && !files.Contains("cfc-84.json")) files.Add("cfc-84.json");
        if (towerTrial && !files.Contains("cfc-32.json")) files.Add("cfc-32.json");
        if (snowTrial && !files.Contains("cfc-27.json")) files.Add("cfc-27.json");
        if (iceTrial && !files.Contains("cfc-79.json")) files.Add("cfc-79.json");
        foreach (var file in files)
        {
            if (string.IsNullOrEmpty(file) || Path.GetFileName(file) != file || !file.StartsWith("cfc-", StringComparison.Ordinal) ||
                !file.EndsWith(".json", StringComparison.Ordinal) || !int.TryParse(file.AsSpan(4, file.Length - 9), out int fileCfc) ||
                fileCfc <= 0 || file != $"cfc-{fileCfc}.json" || DutyDifficultyCatalog.IsCandidate(fileCfc))
                throw new InvalidDataException("Unregistered duty file");
            using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,file)));
            var r = doc.RootElement; var duty = r.GetProperty("duty");
            static int I(JsonElement o, string k) => o.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
            static double[]? P(JsonElement o) => o.ValueKind == JsonValueKind.Array ? o.EnumerateArray().Select(x => x.GetDouble()).ToArray() : null;
            var unlock = duty.TryGetProperty("unlock", out var u) && u.TryGetProperty("msqQuest", out var mq) && mq.ValueKind == JsonValueKind.Object ? I(mq, "id") : 0;
            // a boss row without a single BNpcName (Thornmarch Hard 'final+adds': observedNames only, no placement) is not a boss the session can track
            var bosses = r.TryGetProperty("bosses", out var bs) ? bs.EnumerateArray().Where(b => I(b, "bnpcNameId") > 0 && b.TryGetProperty("tcName", out _))
                .Select(b => new DutyBoss(b.GetProperty("role").GetString() ?? "", I(b, "bnpcNameId"), b.GetProperty("tcName").GetString() ?? "")).ToList() : [];
            var coffers = new List<DutyCoffer>();
            if (r.TryGetProperty("coffers", out var cf) && cf.TryGetProperty("observedLootTables", out var lt))
                foreach (var t in lt.EnumerateArray())
                    coffers.Add(new DutyCoffer(I(t, "treasureRow"), t.TryGetProperty("positions", out var ps) && ps.GetArrayLength() > 0 ? P(ps[0])! : [0, 0, 0],
                        t.GetProperty("itemIds").EnumerateArray().Select(x => x.GetInt32()).ToList()));
            double[]? entrance = r.TryGetProperty("entrance", out var en) && en.TryGetProperty("marker", out var mk) && mk.ValueKind==JsonValueKind.Object && mk.TryGetProperty("position", out var ep) ? P(ep) : null;
            double[]? exit = r.TryGetProperty("exit", out var ex) && ex.ValueKind==JsonValueKind.Object && ex.TryGetProperty("observedExitObjects", out var eo) && eo.GetArrayLength() > 0 ? P(eo[0].GetProperty("position")) : null;
            long gil = r.TryGetProperty("rewards", out var rw) && rw.TryGetProperty("exp_gil", out var eg) && eg.TryGetProperty("InstanceClearGil", out var g) && g.ValueKind == JsonValueKind.Number ? g.GetInt64() : 0;
            var def = new DutyDef(I(duty, "cfc"), duty.GetProperty("tcName").GetString() ?? "", I(duty, "territoryType"), I(duty, "totalPlayers"), I(duty, "levelRequired"),
                I(duty, "levelSync"), I(duty, "timeLimitMin"), unlock, bosses, coffers, entrance, exit, gil) { InstanceContentRow = I(duty, "instanceContentRow") };
            if (manorTrial && file=="cfc-6.json" && (def is not {Cfc:6,Territory:1040,UnlockQuest:66337,TotalPlayers:4,LevelRequired:28}
                || def.Bosses is not [{ Role:"final", BNpcNameId:422 }] || def.Entrance is not {Length:3}))
                throw new InvalidDataException("CFC 6 trial data changed");
            if (totoTrial && file=="cfc-1.json")
            {
                if (def is not {Cfc:1,Territory:1039,UnlockQuest:66050,TotalPlayers:4,LevelRequired:24,LevelSync:27,
                    TimeLimitMin:90,Entrance.Length:3,Bosses:[{Role:"final",BNpcNameId:444}]})
                    throw new InvalidDataException("CFC 1 trial data changed");
                def=def with {Bosses=TrialTargets(dir,1,1039,"f1r1")};
            }
            if (ifritTrial && file=="cfc-56.json")
            {
                if (def is not {Cfc:56,Territory:1045,UnlockQuest:65879,TotalPlayers:4,LevelRequired:20,LevelSync:22,
                    Entrance.Length:3,Bosses:[{Role:"final",BNpcNameId:1185}]})
                    throw new InvalidDataException("CFC 56 trial data changed");
                def=def with {Bosses=TrialTargets(dir,56,1045,"w1fa")};
            }
            if (copperbellTrial && file=="cfc-3.json")
            {
                if (def is not {Cfc:3,Territory:1038,UnlockQuest:66196,TotalPlayers:4,LevelRequired:17,LevelSync:20} ||
                    def.Entrance is not {Length:3} ||
                    def.Bosses.Where(b=>b.Role=="final").Select(b=>b.BNpcNameId).ToArray() is not [101])
                    throw new InvalidDataException("CFC 3 trial data changed");
                var final=TrialTargets(dir,3,1038,"w1d1").Single();
                def=def with {Bosses=def.Bosses.Select(b=>b.Role=="final"?final:b).ToList()};
            }
            if (tamTaraTrial && file=="cfc-2.json")
            {
                if (def is not {Cfc:2,Territory:1037,UnlockQuest:66213,TotalPlayers:4,LevelRequired:16,LevelSync:19} ||
                    def.Entrance is not {Length:3} ||
                    def.Bosses.Where(b=>b.Role=="final").Select(b=>b.BNpcNameId).ToArray() is not [73])
                    throw new InvalidDataException("CFC 2 trial data changed");
                var final=TrialTargets(dir,2,1037,"f1d1").Single();
                def=def with {Bosses=def.Bosses.Select(b=>b.Role=="final"?final:b).ToList()};
            }
            if (sastashaTrial && file=="cfc-4.json")
            {
                if (def is not {Cfc:4,Territory:1036,UnlockQuest:65781,TotalPlayers:4,LevelRequired:15,LevelSync:18} ||
                    def.Entrance is not {Length:3} ||
                    def.Bosses.Where(b=>b.Role=="final").Select(b=>b.BNpcNameId).ToArray() is not [1206])
                    throw new InvalidDataException("CFC 4 trial data changed");
                var final=TrialTargets(dir,4,1036,"s1d1").Single();
                def=def with {Bosses=def.Bosses.Select(b=>b.Role=="final"?final:b).ToList()};
            }
            if (vigilTrial && file=="cfc-11.json" &&
                (def is not {Cfc:11,Territory:1042,UnlockQuest:66488,TotalPlayers:4,LevelRequired:41,LevelSync:43}
                 || def.Bosses is not [{Role:"final",BNpcNameId:1680}] || def.Entrance is not {Length:3}))
                throw new InvalidDataException("CFC 11 trial data changed");
            if (vigilTrial && file=="cfc-11.json") def=def with {Bosses=TrialTargets(dir,11,1042,"r1d1")};
            if (brayTrial && file=="cfc-8.json" && (def is not {Cfc:8,Territory:1041,UnlockQuest:66368,TotalPlayers:4,LevelRequired:32}
                || def.Bosses is not [{Role:"final",BNpcNameId:1279}] || def.Entrance is not {Length:3}))
                throw new InvalidDataException("CFC 8 trial data changed");
            if (manorTrial && file=="cfc-6.json") def=def with {Bosses=TrialTargets(dir,6,1040,"f1d2")};
            if (brayTrial && file=="cfc-8.json") def=def with {Bosses=TrialTargets(dir,8,1041,"s1d2")};
            if (titanTrial!=null && file=="cfc-57.json")
            {
                if (def is not {Cfc:57,Territory:1046,UnlockQuest:66393,TotalPlayers:4,LevelRequired:34,LevelSync:36}
                    || def.Bosses.Count!=0 || def.Entrance is not [0,0,24] || def.Exit is not [0,0,-10]
                    || titanTrial is not {Role:"final",BNpcNameId:1801,RequiredSpawn:not null})
                    throw new InvalidDataException("CFC 57 trial data changed");
                def=def with { Bosses=[titanTrial] };
            }
            if (garudaTrial!=null && file=="cfc-58.json")
            {
                if (def is not {Cfc:58,Territory:1047,UnlockQuest:66055,TotalPlayers:4,LevelRequired:44,LevelSync:46}
                    || def.Bosses.Count!=0 || def.Entrance!=null || def.Exit!=null
                    || garudaTrial is not {Role:"final",BNpcNameId:1644} || garudaTrial.RequiredSpawn!=(4246177L,239))
                    throw new InvalidDataException("CFC 58 trial data changed");
                // Adapted staging position from r1fa event object 4247837. Not a measured entrance.
                def=def with { Bosses=[garudaTrial], Entrance=[0.5065472,-1.935848,14.11057] };
            }
            if (castrumTrial && file=="cfc-15.json" &&
                (def is not {Cfc:15,Territory:1043,UnlockQuest:69409,TotalPlayers:4,LevelRequired:50,LevelSync:50,TimeLimitMin:90}
                 || def.Bosses.Count!=0 || def.Entrance is not [264.95,87.4489,-95.4456]))
                throw new InvalidDataException("CFC 15 trial data changed");
            if (castrumTrial && file=="cfc-15.json") def=def with {Bosses=TrialTargets(dir,15,1043,"w1d4")};
            if (praetoriumTrial && file=="cfc-16.json")
            {
                if (def is not {Cfc:16,Territory:1044,UnlockQuest:70058,TotalPlayers:4,LevelRequired:50,LevelSync:50,TimeLimitMin:120}
                    || def.Bosses.Count!=0 || def.Entrance is not [135.9432,187.0393,0.4456])
                    throw new InvalidDataException("CFC 16 trial data changed");
                def=def with {Bosses=TrialTargets(dir,16,1044,"w1d5")};
            }
            if (ultimaTrial && file=="cfc-830.json")
            {
                if (def is not {Cfc:830,Territory:1048,UnlockQuest:70058,TotalPlayers:4,LevelRequired:50,LevelSync:50,TimeLimitMin:60}
                    || I(duty,"instanceContentRow")!=20082 || def.Bosses.Count!=0 || def.Entrance!=null)
                    throw new InvalidDataException("CFC 830 trial data changed");
                def=def with {Bosses=TrialTargets(dir,830,1048,"w1d5"),Entrance=[-753.5865,-400.1316,-600.0217]};
            }
            if (file=="cfc-72.json")
            {
                if (!leviathanCombat) throw new InvalidDataException("CFC 72 requires the field trial");
                def=LeviathanTargets(dir,r,def);
            }
            if (moogleCombat && file=="cfc-66.json")
                def=def with { MoogleCombat=MoogleTarget(r,def), FieldFinalOnly=true };
            if (file=="cfc-77.json")
            {
                if (!thunderTrial && !thunderCombat) throw new InvalidDataException("CFC 77 requires explicit field review");
                var target=ThunderTarget(dir,r,def);
                def=thunderCombat ? def with { ThunderCombat=target, FieldFinalOnly=true }
                                  : def with { ThunderObservation=target, FieldFinalOnly=true };
            }
            if (riftTrial && file=="cfc-84.json" &&
                (def is not {Cfc:84,Territory:426,UnlockQuest:65905,TotalPlayers:8,LevelRequired:50,LevelSync:50,
                    TimeLimitMin:60,Entrance.Length:3,Bosses:[]} || I(duty,"instanceContentRow")!=20029 ||
                 I(r.GetProperty("entrance").GetProperty("marker"),"instanceId")!=5649516 ||
                 !def.Entrance.All(double.IsFinite)))
                throw new InvalidDataException("CFC 84 trial data changed");
            if (towerTrial && file=="cfc-32.json" &&
                (def is not {Cfc:32,Territory:1063,UnlockQuest:65902,TotalPlayers:4,LevelRequired:50,LevelSync:50,
                    TimeLimitMin:90,Entrance.Length:3,Bosses:[]} || I(duty,"instanceContentRow")!=32 ||
                 I(r.GetProperty("entrance").GetProperty("marker"),"instanceId")!=5072294 ||
                 !def.Entrance.All(double.IsFinite)))
                throw new InvalidDataException("CFC 32 trial data changed");
            if (snowTrial && file=="cfc-27.json" &&
                (def is not {Cfc:27,Territory:1062,UnlockQuest:65611,TotalPlayers:4,LevelRequired:50,LevelSync:50,
                    TimeLimitMin:90,Entrance.Length:3,Bosses:[]} || I(duty,"instanceContentRow")!=27 ||
                 I(r.GetProperty("entrance").GetProperty("marker"),"instanceId")!=4725485 ||
                 !def.Entrance.All(double.IsFinite)))
                throw new InvalidDataException("CFC 27 trial data changed");
            if (iceTrial && file=="cfc-79.json" &&
                (def is not {Cfc:79,Territory:377,UnlockQuest:65620,TotalPlayers:8,LevelRequired:50,LevelSync:50,
                    TimeLimitMin:60,Entrance.Length:3,Bosses:[]} || I(duty,"instanceContentRow")!=20024 ||
                 I(r.GetProperty("entrance").GetProperty("marker"),"instanceId")!=4738602 ||
                 !def.Entrance.All(double.IsFinite)))
                throw new InvalidDataException("CFC 79 trial data changed");
            if (def.Cfc != fileCfc || !res.TryAdd(def.Cfc, def))
                throw new InvalidDataException($"CFC {fileCfc} mismatched or duplicated");
        }
        return new DutyCatalog(res);
    }
}

/// <summary>One recruited slot of the duty party (the player holds one slot of its own role).</summary>
public sealed record DutySlot(int Party, int Slot, string Role, bool Player);

public static class DutyParty
{
    public static bool HasFullParty(IReadOnlyList<DutySlot> party, int size) =>
        size is 4 or 8 && party.Count == size &&
        party.All(p => p is { Party: 0, Slot: >= 0 } && p.Slot < size) && party.Select(p => p.Slot).Distinct().Count() == size &&
        party.Count(p => p.Player) == 1 && party.Count(p => p.Role == "tank") == size / 4 &&
        party.Count(p => p.Role == "healer") == size / 4 && party.Count(p => p.Role == "damage") == size / 2;

    /// <summary>Role slots for a party size: 4 = tank, healer, damage, damage; 8 = 2 tanks, 2 healers, 4 damage. 24 (alliance) is refused
    /// (rules-design.md 3: EncounterSet / AddCompanions cannot hold it; alliance list packets unknown, M8). The leader takes one slot of its role
    /// (a role the sheet does not list becomes a damage slot).</summary>
    public static List<DutySlot>? Plan(int totalPlayers, string leaderRole)
    {
        string[] roles = totalPlayers switch
        {
            4 => ["tank", "healer", "damage", "damage"],
            8 => ["tank", "tank", "healer", "healer", "damage", "damage", "damage", "damage"],
            _ => []
        };
        if (roles.Length == 0) return null;
        var want = leaderRole is "tank" or "healer" ? leaderRole : "damage";
        var taken = false;
        return roles.Select((r, i) => { var p = !taken && r == want; taken |= p; return new DutySlot(0, i, r, p); }).ToList();
    }
}

public enum DutyPhase { None, Registered, Entered, Cleared, Left }

/// <summary>Pure in-memory duty session (one character). The host turns each outcome into a duty-result.</summary>
public sealed partial class DutySession
{
    public DutyDef Duty { get; }
    public int Instance { get; }
    internal string? ThunderRegistration { get; set; }
    public bool ThunderDefeatObserved { get; private set; }
    public bool ThunderFieldCleared { get; private set; }

    // Private to the run and field assemblies. Only a verified death in this party's field may reach here.
    internal bool CompleteThunderField(int territory, int nameId, long site, int baseId)
    {
        if (Phase!=DutyPhase.Entered || Instance<=0 || ThunderFieldCleared || !HasFullParty() ||
            string.IsNullOrEmpty(ThunderRegistration) || Launch.Territory!=152 || territory!=374 ||
            Duty is not { Cfc:77, Territory:374, InstanceContentRow:20022, UnlockQuest:69421, TotalPlayers:8,
                Bosses:[], FieldFinalOnly:true, ThunderObservation:null, ThunderCombat:{} target } ||
            (site,baseId,nameId)!=(target.Placement,target.BaseId,target.NameId) ||
            (site,baseId,nameId)!=(4712010,2987,2832)) return false;
        ThunderFieldCleared=true;
        BossesDown.Add(nameId);
        Phase=DutyPhase.Cleared;
        return true;
    }

    public bool ObserveThunderDefeat(int territory, int nameId, long site, int baseId)
    {
        if (Phase!=DutyPhase.Entered || Instance<=0 || ThunderDefeatObserved || !HasFullParty() ||
            string.IsNullOrEmpty(ThunderRegistration) || Launch.Territory!=152 || territory!=374 ||
            Duty is not { Cfc:77, Territory:374, InstanceContentRow:20022, UnlockQuest:69421, TotalPlayers:8,
                Bosses:[], ThunderObservation:{} target } ||
            (site,baseId,nameId)!=(target.Placement,target.BaseId,target.NameId)) return false;
        ThunderDefeatObserved=true;
        return true;
    }

    internal string? RiftRegistration { get; set; }
    internal string? TowerRegistration { get; set; }
    internal string TrialAttempt { get; } = Guid.NewGuid().ToString("N");
    internal string? TrialRegistration { get; set; }
    internal string? SnowRegistration { get; set; }
    internal string? IceRegistration { get; set; }
    internal string? ManorRegistration { get; set; }
    public bool ManorBound => Duty is {Cfc:6,Territory:1040,UnlockQuest:66337,
        Bosses:[{Role:"final",BNpcNameId:422,RequiredSpawn:(3632938,255)}]};
    internal string? TotoRegistration { get; set; }
    public bool TotoBound => !Duty.FieldFinalOnly && Duty is {Cfc:1,Territory:1039,UnlockQuest:66050,
        Bosses:[{Role:"final",BNpcNameId:444,RequiredSpawn:(3446839,259)}]};
    public DutyPhase Phase { get; private set; } = DutyPhase.Registered;
    public List<DutySlot> Party { get; }
    public HashSet<int> BossesDown { get; } = [];
    public HashSet<int> CoffersOpened { get; } = [];
    public int Wipes { get; private set; }
    public long StartedTick { get; private set; }
    public (int Territory, double X, double Y, double Z, double Rot) Launch { get; }
    private readonly HashSet<int> given = [];

    public DutySession(DutyDef duty, int instance, List<DutySlot> party, (int, double, double, double, double) launch) { Duty = duty; Instance = instance; Party = party; Launch = launch; }

    // The party list can change between registration, the director result and quest credit.
    internal bool HasFullParty() => DutyParty.HasFullParty(Party, Duty.TotalPlayers);

    // Only the server-side encounter controller may report a clear.
    // ContentFinderCondition and InstanceContent IDs differ for both 70058 duties.
    public bool DirectorCleared(int instance, int territory, int content)
    {
        if (HasExpansionObjectives(Duty.Cfc)) return ConfirmExpansion(instance,territory,content);
        // Review sessions must not turn a test director call into a reward.
        if (Duty.ThunderObservation != null || Duty.ThunderCombat != null || Duty.MoogleCombat != null || Duty.LeviathanCombat != null) return false;
        if (Phase!=DutyPhase.Entered || instance!=Instance || instance<=0 ||
            (Duty.InstanceContentRow != 0 && Duty.InstanceContentRow != content) ||
            Duty.TotalPlayers!=(Duty.Cfc is 66 or 72 or 77 or 79 or 84 ? 8 : 4) || territory!=Duty.Territory ||
            (Duty.Cfc,Duty.UnlockQuest,territory,content) is not
            ((66,66726,1067,20011) or (72,66897,281,20017) or (77,69421,374,20022) or (84,65905,426,20029) or (32,65902,1063,32) or (79,65620,377,20024) or (27,65611,1062,27) or (15,69409,1043,15) or (16,70058,1044,86) or (830,70058,1048,20082))) return false;
        if (Duty.Cfc is 27 or 32 or 66 or 72 or 77 or 79 or 84)
        {
            // No death binding. A trusted result must refer to the registered full party.
            var token=Duty.Cfc switch {66 or 72=>TrialRegistration,77=>ThunderRegistration,27=>SnowRegistration,32=>TowerRegistration,79=>IceRegistration,84=>RiftRegistration,_=>null};
            if (string.IsNullOrEmpty(token) || Duty.Bosses.Count!=0 || !HasFullParty()) return false;
        }
        if (Duty.Cfc is 15 or 16 or 830 && Duty.Bosses.Count>0 && !AllSitesDefeated) return false;
        if (Duty.Cfc==15 && Duty.Bosses.Count>0 && !BossesDown.IsSupersetOf([557,2116,2118])) return false;
        if (Duty.Cfc==16 && Duty.Bosses.Count>0 && !BossesDown.IsSupersetOf([2134,2135,2136])) return false;
        if (Duty.Cfc==830 && Duty.Bosses.Count>0 && (!UltimaSecondPhase || !BossesDown.Contains(2137))) return false;
        Phase=DutyPhase.Cleared;
        return true;
    }

    // The current group can finish in any order. A phase marker ends a group,
    // so another body with the same display name cannot consume it twice.
    private readonly HashSet<(long Site,int Base)> defeatedSites = [];
    private bool AllSitesDefeated => Duty.Bosses.Count>0 && Duty.Bosses.All(b=>
        b.RequiredSpawn is {} key && defeatedSites.Contains(key));

    private DutyBoss? CurrentTarget(int nameId,long site,int baseId)
    {
        if (Phase!=DutyPhase.Entered || Instance<=0 || defeatedSites.Contains((site,baseId))) return null;
        foreach(var boss in Duty.Bosses)
        {
            if (boss.RequiredSpawn is not {} key) return null;
            if (defeatedSites.Contains(key)) continue;
            if (boss.BNpcNameId==nameId && key==(site,baseId)) return boss;
            if (boss.Role=="phase") break;
        }
        return null;
    }

    public bool UltimaSecondPhase => Duty.Cfc==830 && defeatedSites.Contains((4305689L,1974));
    public bool ExpectedUltima(int nameId,long site,int baseId) =>
        nameId==2137 && Duty is {Cfc:830,Territory:1048,UnlockQuest:70058,TotalPlayers:4,Bosses.Count:2} &&
        (site,baseId)==(UltimaSecondPhase ? (4305719L,1975) : (4305689L,1974)) &&
        Duty.Bosses[UltimaSecondPhase?1:0].RequiredSpawn==(site,baseId) &&
        CurrentTarget(nameId,site,baseId)!=null;

    public string? TrialDefeat(int nameId,long site,int baseId)
    {
        bool ultima=Duty.Cfc==830;
        if (ultima && !ExpectedUltima(nameId,site,baseId)) return "ultima-phase-required";
        if (!ultima && (Duty is not {TotalPlayers:4,Bosses.Count:3} ||
            (Duty.Cfc,Duty.Territory,Duty.UnlockQuest) is not ((15,1043,69409) or (16,1044,70058))))
            return "trial-placement-required";
        if (CurrentTarget(nameId,site,baseId) is not {} target) return "trial-placement-required";
        int content=Duty.Cfc switch {15=>15,16=>86,830=>20082,_=>0};
        if (Duty.InstanceContentRow!=0 && Duty.InstanceContentRow!=content) return "trial-placement-required";
        if (target.Role!="phase" && !BossesDown.Add(nameId)) return "trial-placement-required";
        defeatedSites.Add((site,baseId));
        if (AllSitesDefeated && !DirectorCleared(Instance,Duty.Territory,content))
        {
            defeatedSites.Remove((site,baseId));
            if (target.Role!="phase") BossesDown.Remove(nameId);
            return ultima ? "ultima-result-required" : "trial-placement-required";
        }
        return null;
    }

    public string? Enter(long tick)
    {
        if (Phase != DutyPhase.Registered) return "not-registered";
        if (DutyDifficultyCatalog.IsCandidate(Duty.Cfc)) return "difficulty-binding-required";
        if (HasExpansionObjectives(Duty.Cfc) && (!ExpansionDutySteps.Enabled || !ExpansionRosterCurrent))
            return "expansion-registration-required";
        if (Duty.LeviathanCombat!=null && !LeviathanPartyCurrent) return "leviathan-registration-required";
        if (Duty.MoogleCombat!=null && !MooglePartyCurrent) return "moogle-registration-required";
        Phase = DutyPhase.Entered; StartedTick = tick; return null;
    }

    /// <summary>A boss died (BNpcName). The final boss clears the duty. Unknown names are refused.</summary>
    public string? BossDown(int bnpcNameId, long placement=0, int baseId=0)
    {
        if (Phase != DutyPhase.Entered) return "not-in-duty";
        if (Duty.Cfc==15) return "castrum-result-required";
        if (HasExpansionObjectives(Duty.Cfc)) return "expansion-objective-required";
        // Only the observation-based field review lacks a final. An independent
        // 69421 result contract can supply its own authoritative encounter.
        if (Duty.Cfc is 16 or 830 || Duty.ThunderObservation is not null || Duty.ThunderCombat is not null || Duty.MoogleCombat is not null || Duty.LeviathanCombat is not null) return "director-result-required";
        if (Duty.Bosses.All(b => b.BNpcNameId != bnpcNameId)) return "not-a-boss";
        if (Duty.Cfc is 1 or 2 or 3 or 4 or 56 && Duty.Bosses.Any(b=>b.BNpcNameId==bnpcNameId &&
            b.RequiredSpawn is {} source && source!=(placement,baseId)))
            return Duty.Cfc switch { 1=>"toto-placement-required", 56=>"ifrit-placement-required", 2=>"tam-tara-placement-required", 3=>"copperbell-placement-required", _=>"sastasha-placement-required" };
        if (Duty.Cfc is 6 or 8 && (Duty.Bosses is not [{RequiredSpawn:{} required}] ||
            required!=(placement,baseId) || (Duty.Cfc,Duty.Territory,placement,baseId) is not
                ((6,1040,3632938L,255) or (8,1041,3977791L,428)))) return "boss-placement-required";
        if (Duty.Cfc==11 && (Duty.Territory!=1042 || Duty.Bosses is not [{RequiredSpawn:{} vigil}] ||
            vigil!=(placement,baseId) || vigil!=(4001014L,1455))) return "vigil-placement-required";
        if (Duty.Cfc==57 && (Duty.Territory!=1046 || Duty.Bosses is not [{RequiredSpawn:{} spawn}] ||
            spawn!=(placement,baseId) || placement<=0 || baseId<=0)) return "titan-placement-required";
        if (Duty.Cfc==58 && (Duty.Territory!=1047 || Duty.Bosses is not [{RequiredSpawn:{} garuda}] ||
            garuda!=(placement,baseId) || garuda!=(4246177L,239))) return "garuda-placement-required";
        BossesDown.Add(bnpcNameId);
        if (Duty.Bosses.Any(b => b.Role == "final" && b.BNpcNameId == bnpcNameId)
            && Duty.Bosses.Where(b => b.Role == "final").All(b => BossesDown.Contains(b.BNpcNameId))) Phase = DutyPhase.Cleared;
        return null;
    }

    /// <summary>Open coffer <paramref name="index"/> (observed loot table order). Only after the clear for the final coffer, any time in the duty for
    /// the others (implementation_choice). Returns the awarded item id (deterministic: first id of the pool not yet given) or a refusal.</summary>
    public (int Item, string? Reason) OpenCoffer(int index)
    {
        if (Phase is not (DutyPhase.Entered or DutyPhase.Cleared)) return (0, "not-in-duty");
        if (Duty.MoogleCombat!=null && (!MoogleFieldCleared || !MooglePartyCurrent)) return (0, "moogle-clear-required");
        if (index < 0 || index >= Duty.Coffers.Count) return (0, "unknown-coffer");
        if (!CoffersOpened.Add(index)) return (0, "already-opened");
        var item = Duty.Coffers[index].ItemIds.FirstOrDefault(i => !given.Contains(i));
        if (item != 0) given.Add(item);
        return (item, null);
    }

    public static bool RetryCoffer(string? reason) =>
        reason is "bag-full" or "stack-full" && Environment.GetEnvironmentVariable("OF_E27_LOOT_COFFERS") == "1";

    // Called immediately after a failed grant. OpenCoffer always selects an item not previously given.
    public void ReturnCoffer(int index, int item)
    {
        if (item != 0 && CoffersOpened.Contains(index) && Duty.Coffers[index].ItemIds.Contains(item) && given.Remove(item))
            CoffersOpened.Remove(index);
    }

    /// <summary>Wipe (implementation_choice): every member revives at the room entrance, the current boss resets; the timer keeps running.</summary>
    public string? Wipe()
    {
        if (Phase != DutyPhase.Entered) return "not-in-duty";
        ThunderDefeatObserved=false;
        Wipes++;
        return null;
    }

    public bool TimedOut(long tick, int ticksPerSecond) => Phase == DutyPhase.Entered && tick - StartedTick > (long)Duty.TimeLimitMin * 60 * ticksPerSecond;

    public string? Leave() { if (Phase is DutyPhase.None or DutyPhase.Left) return "not-in-duty"; Phase = DutyPhase.Left; return null; }
}
