using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

static void Check(bool condition) { if (!condition) throw new InvalidDataException("Solo party regression"); }
var catalog = DutyCatalog.Load(args[0]);
var files = Directory.EnumerateFiles(args[0], "cfc-*.json", SearchOption.AllDirectories)
    .Select(File.ReadAllBytes).ToDictionary(bytes => JsonNode.Parse(bytes)!["duty"]!["cfc"]!.GetValue<int>());
Check(catalog.Duties.Count == 33 && files.Count == 33);
int mismatch = 0;
foreach (var (cfc, raw) in files)
{
    Check(catalog.Duties[cfc].TotalPlayers == 1);
    foreach (var role in new[] { "tank", "healer", "damage" })
    {
        Check(NativeSoloDutyParty.Plan(cfc, raw, role) is null);
        foreach (var ending in new[] { "\n", "\r\n" })
        {
            var checkout = Encoding.UTF8.GetBytes(Encoding.UTF8.GetString(raw).ReplaceLineEndings(ending));
            var team = NativeSoloDutyParty.Plan(cfc, checkout, role, true);
            Check(team is [{ Party: 0, Slot: 0, Player: true }] && team[0].Role == role);
        }
        foreach (var size in new[] { 4, 8 })
        {
            var team = DutyParty.Plan(size, role)!;
            Check(team.Count == size && team.Count(s => s.Player) == 1);
        }
    }
    Check(NativeSoloDutyParty.Plan(cfc, raw, "invalid", true) is null);
    foreach (var other in files.Keys.Where(k => k != cfc))
    {
        Check(NativeSoloDutyParty.Plan(other, raw, "tank", true) is null);
        mismatch++;
    }
    foreach (var field in new[] { "totalPlayers", "territoryType", "levelRequired", "cfc" })
    {
        var clone = JsonNode.Parse(raw)!;
        clone["duty"]![field] = field == "totalPlayers" ? 8 : -1;
        var forged = Encoding.UTF8.GetBytes(clone.ToJsonString());
        Check(NativeSoloDutyParty.Plan(cfc, forged, "tank", true) is null);
    }
    Check(NativeSoloDutyParty.Plan(cfc, Array.Empty<byte>(), "damage", true) is null);
    foreach (var other in new[] { 1, 16, 61, 72, 830, 5061, -1 })
        Check(NativeSoloDutyParty.Plan(other, raw, "damage", true) is null);
}
Check(DutyParty.Plan(1, "damage") is null && mismatch == 1056);
Console.WriteLine("PASS 33 duties x 3 roles x 2 line endings; each one player and no companions; 1056 cross-duty mismatches refused; modified and unknown inputs refused; 4/8 unchanged");