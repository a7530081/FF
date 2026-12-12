using System.Text;
using System.Text.Json.Nodes;
using Reimagined.Runs;

var folder = args[0];
var catalog = DutyCatalog.Load(folder);
var single = catalog.Duties[867];
var raw = File.ReadAllBytes(Path.Combine(folder, "cfc-867.json"));
void Require(bool yes) { if (!yes) throw new InvalidOperationException("Solo admission check failed"); }

Require(single.TotalPlayers == 1 && single.Territory == 1052 && single.LevelRequired == 50);
foreach (var role in new[] { "tank", "healer", "damage" })
{
    Require(NativeSoloDutyParty.Plan(single.Cfc, raw, role) is null);
    var party = NativeSoloDutyParty.Plan(single.Cfc, raw, role, true);
    Require(party is [{ Party: 0, Slot: 0, Player: true }] && party[0].Role == role);
    Require(DutyParty.Plan(1, role) is null);
    foreach (var size in new[] { 4, 8 })
    {
        var regular = DutyParty.Plan(size, role)!;
        Require(regular.Count == size && regular.Count(slot => slot.Player) == 1);
    }
}
foreach (var cfc in new[] { 1, 16, 61, 72, 830, 5061, 1052, 0, -1, 99999 })
    Require(NativeSoloDutyParty.Plan(cfc, raw, "tank", true) is null);
Require(NativeSoloDutyParty.Plan(867, [], "tank", true) is null);
Require(NativeSoloDutyParty.Plan(867, raw, "unknown", true) is null);
var text = Encoding.UTF8.GetString(raw);
foreach (var ending in new[] { "\n", "\r\n" })
{
    var checkout = Encoding.UTF8.GetBytes(text.ReplaceLineEndings(ending));
    Require(NativeSoloDutyParty.Plan(867, checkout, "tank", true) is [{ Player: true }]);
}
foreach (var field in new[] { "cfc", "totalPlayers", "instanceContentRow", "territoryType", "levelRequired" })
{
    foreach (var bad in new[] { 4, 8, -1 })
    {
        var changed = JsonNode.Parse(text)!;
        changed["duty"]![field] = bad;
        Require(NativeSoloDutyParty.Plan(867, Encoding.UTF8.GetBytes(changed.ToJsonString()), "tank", true) is null);
    }
}
Require(NativeSoloDutyParty.Plan(867, Encoding.UTF8.GetBytes(text.Replace("拉哈布雷亞","仿冒")), "tank", true) is null);
Console.WriteLine("PASS CFC867 three player roles, one player and zero companions; 4/8 intact; disabled, other content and forged definitions refused");