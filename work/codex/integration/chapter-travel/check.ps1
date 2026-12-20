$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$python = Join-Path $root 'work/original-client-study/venv/Scripts/python.exe'
$rows = & $python -I -S -B -X utf8 (Join-Path $PSScriptRoot 'verify.py') --rows
if ($LASTEXITCODE -ne 0) { throw 'Marker validation failed' }

# Compile just the catalog and the guard in memory. The host position and session
# state are synthetic. The application, its store and all network listeners stay off.
function Read-ChapterSource([string]$path) {
    [IO.File]::ReadAllText((Join-Path $root $path))
}
function Get-ChapterPart([string]$path) {
    $source = Read-ChapterSource $path
    $source.Substring($source.IndexOf('namespace Reimagined.Runs;') + 'namespace Reimagined.Runs;'.Length)
}
$hostText = Read-ChapterSource 'src/Reimagined.OriginalFront/TravelHost.cs'
$start = $hostText.IndexOf('internal TravelCatalog? ChapterCatalog')
$end = $hostText.IndexOf('private static string Code(Exception e)')
if ($start -lt 0 -or $start -ge $end) { throw 'Guard not found' }
$guard = $hostText.Substring($start, $end - $start)
$reach = [regex]::Match((Read-ChapterSource 'src/Reimagined.Server/TerritoryNpcs.cs'), 'public const double AetheryteRange[^;]+;').Value
$height = [regex]::Match((Read-ChapterSource 'src/Reimagined.Runs/StoryQuests.cs'), 'public const double ReachRange[^;]+;').Value
$source = @"
#nullable enable
using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.IO;
using System.Linq;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.OriginalFront;
namespace Reimagined.Runs {
    public class ClientQuestLog { public HashSet<int> Completed { get; } = new(); }
    public class StoryBook { $height }
    $(Get-ChapterPart 'src/Reimagined.Runs/ClientTravel.cs')
    $(Get-ChapterPart 'src/Reimagined.Runs/TravelCatalog.ChapterAetherytes.cs')
}
namespace Reimagined.Server { public class TerritoryNpcs { $reach } }
namespace Reimagined.OriginalFront {
    public class TravelHost {
        public Func<bool>? inDuty;
        public int Territory;
        public bool Combat;
        TravelCtx Ctx() => new(Territory, Combat);
        $guard
    }
}
"@
$checks = @'
public static class ChapterChecks
{
    private sealed record Row(int id, int zone, string bg, long pop, bool approved, double[] pos,
        double yaw, long marker, double[] xyz, int group, bool listed, int x, int y);
    public static string Run(string dir, string targets)
    {
        int checks = 0;
        void Check(bool yes, string message)
        {
            if (!yes) throw new InvalidDataException(message);
            checks++;
        }
        var rows = JsonSerializer.Deserialize<Row[]>(targets)!;
        var index = rows.ToDictionary(x => (x.zone, x.pop));
        bool Match(int zone, string bg, long pop, double[] pos, double yaw)
        {
            if (!index.TryGetValue((zone, pop), out var r) || !r.approved || r.bg != bg) return false;
            return Math.Abs(Math.IEEERemainder(yaw - r.yaw, Math.Tau)) <= .0001 &&
                r.pos.Zip(pos, (a,b) => Math.Pow(a-b,2)).Sum() <= .002*.002;
        }
        var baseline = TravelCatalog.Load(dir).WithFlight(FlightData.Load(Path.Combine(dir, "flight-e17.json")));
        var fixture = new JsonObject { ["op"]="attune", ["id"]=98, ["ctx"]=7 };
        foreach (var (a, b) in new[] {("0","0"), ("1","0"), ("0","1"), ("1","1")})
        {
            Environment.SetEnvironmentVariable("OF_MSQ_BATCH", a);
            Environment.SetEnvironmentVariable("OF_EXPANSION_TERRAIN", b);
            if (a == "1" && b == "1") break;
            Check(ReferenceEquals(baseline, baseline.WithChapterAetherytes(dir, Match, _=>{})), "inactive profile");
            Check(TravelHost.ChapterAttuneRefusal(null, fixture) is null, "inactive guard");
        }
        var cat = baseline.WithChapterAetherytes(dir, Match, Console.WriteLine);
        Check(cat.ChapterCrystals.Count == 141 && cat.Aetherytes.Count == 209, "wrong added count");
        Check(cat.Flight == baseline.Flight && cat.Mounts == baseline.Mounts &&
              cat.CityFlights == baseline.CityFlights && cat.Territories == baseline.Territories &&
              cat.ZoneLines == baseline.ZoneLines, "unrelated catalog changed");
        Check(ReferenceEquals(cat, cat.WithChapterAetherytes(dir, Match, _=>{})), "second registration");
        Check(ReferenceEquals(baseline, baseline.WithChapterAetherytes(Path.Combine(dir,"missing"), Match, _=>{})), "missing sheet");
        Check(ReferenceEquals(baseline, baseline.WithChapterAetherytes(dir, (z,b,p,v,f)=>false, _=>{})), "missing maps");
        foreach (var (id, stop) in baseline.Aetherytes)
        {
            fixture["id"] = id;
            Check(ReferenceEquals(stop, cat.Aetherytes[id]), "original changed");
            Check(TravelHost.ChapterAttuneRefusal(null, fixture) is null, "original blocked");
        }
        foreach (var id in new[] {91,92,120,123,124,126,131,156,160,190,197,225,226,227,228,229,237})
        {
            fixture["id"] = id;
            Check(!cat.Aetherytes.ContainsKey(id), "hidden or unserved ID accepted");
            Check(TravelHost.ChapterAttuneRefusal(new TravelHost {ChapterCatalog=cat}, fixture) != null, "missing marker accepted");
        }
        var bad = baseline.WithChapterAetherytes(dir, (z,b,p,v,f)=>Match(z,b,p,v,f+0.1), _=>{});
        Check(ReferenceEquals(bad, baseline), "mismatched yaw");
        var wrong = baseline.WithChapterAetherytes(dir, (z,b,p,v,f)=>Match(z,b,p,[v[0]+1,v[1],v[2]],f), _=>{});
        Check(ReferenceEquals(wrong, baseline), "mismatched position");
        var noHub = baseline.WithChapterAetherytes(dir, (z,b,p,v,f)=>Match(z,b,p,v,f) &&
            !(z == 962 && index[(z,p)].listed), _=>{});
        Check(noHub.ChapterCrystals.Count == 134 && !noHub.Network(182).Any(), "orphan shards");
        foreach (var r in rows.Where(r=>r.approved))
        {
            var spot = cat.ChapterCrystals[r.id];
            var stop = cat.Aetherytes[r.id];
            Check(spot.InstanceId == r.marker && spot.Territory == r.zone && spot.Id == r.id, "marker identity");
            Check(stop.Territory == r.zone && stop.Group == r.group && stop.TeleportListed == r.listed &&
                  stop.RequiredQuest == null && !stop.Invisible, "visibility or group");
            Check(Match(r.zone,r.bg,r.pop,stop.Arrival!,stop.ArrivalFacing), "wrong pop");
            Check(cat.Telepo[r.zone] == (r.x,r.y), "fare inputs");
            var origin = baseline.Telepo[130];
            long fee = Math.Clamp(100L+(long)Math.Round(.25*Math.Sqrt(Math.Pow(origin.X-r.x,2)+Math.Pow(origin.Y-r.y,2))),100L,999L);
            Check(cat.Fee(130,r.zone)==fee && cat.Fee(r.zone,130)==fee, "fare result");
            if (stop.Group > 0)
                Check(cat.Network(r.id).Count(n=>n.TeleportListed)==1 && cat.Network(r.id).All(n=>n.Territory==r.zone || r.group==4 && (n.Territory is 418 or 419 || n is {Id:88, Invisible:true})), "network");
            var here = new Vector3((float)r.xyz[0], (float)r.xyz[1], (float)r.xyz[2]);
            Vector3? feet = here;
            var host = new TravelHost {ChapterCatalog=cat, Territory=r.zone, ChapterFeet=()=>feet};
            var msg = JsonNode.Parse($"{{\"op\":\"attune\",\"ctx\":52,\"id\":{r.id},\"instance\":{r.marker}}}")!.AsObject();
            bool Blocked() => TravelHost.ChapterAttuneRefusal(host,msg) != null;
            Check(!Blocked(), "real marker rejected");
            msg["instance"] = r.marker + 1;
            Check(Blocked(), "wrong marker");
            msg.Remove("instance");
            Check(Blocked(), "missing marker");
            msg["instance"] = (int)r.marker;
            host.Territory = 130;
            Check(Blocked(), "wrong territory");
            host.Territory = r.zone;
            feet = here + new Vector3(r.listed ? 8.1f : 4.1f,0,0);
            Check(Blocked(), "over horizontal range");
            feet = here + Vector3.UnitY*6.1f;
            Check(Blocked(), "over vertical range");
            feet = null;
            Check(Blocked(), "missing host position");
            feet = new Vector3(float.NaN,here.Y,here.Z);
            Check(Blocked(), "non-finite location");
            feet = here;
            host.Combat = true;
            Check(Blocked(), "combat");
            host.Combat = false;
            host.inDuty = ()=>true;
            Check(Blocked(), "duty");
            host.inDuty = ()=>false;
            Check(!Blocked(), "valid int marker rejected");
        }
        var prices = (Dictionary<int,(double,double)>)baseline.Telepo;
        prices[612] = (1,2);
        Check(ReferenceEquals(baseline,baseline.WithChapterAetherytes(dir,Match,_=>{})), "conflicting price accepted");
        prices.Remove(612);
        Check(baseline.Aetherytes.Count == 68 && baseline.ChapterCrystals.Count==0, "input mutated");
        return $"{checks} checks passed; 141 physical markers, 80 mains and 61 shards";
    }
}
'@
Add-Type -TypeDefinition ($source + [Environment]::NewLine + $checks) -Language CSharp -CompilerOptions '/warnaserror'
$oldBatch = $env:OF_MSQ_BATCH
$oldTerrain = $env:OF_EXPANSION_TERRAIN
try {
    [ChapterChecks]::Run((Join-Path $root 'data/original-client/travel'), $rows)
} finally {
    $env:OF_MSQ_BATCH = $oldBatch
    $env:OF_EXPANSION_TERRAIN = $oldTerrain
}
