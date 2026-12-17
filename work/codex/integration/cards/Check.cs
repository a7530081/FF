using Reimagined.OriginalFront;
using Reimagined.Runs;
using System.Text.Json;

int count = 0, failed = 0;
void Verify(bool ok, string what)
{
    count++;
    Console.WriteLine($"{(ok ? "PASS" : "FAIL")} {what}");
    if (!ok) failed++;
}
try
{
    // Read only the JSON hunk as evidence. No application or execution of the source patch.
    var patch = File.ReadLines(Path.Combine(args[0], "work/codex/systems/gold-saucer/cards-tickets/deal-rules/deal.patch"));
    var records = patch.SkipWhile(s => s != "+++ b/triple_triad_deal_native.json").Skip(2)
        .TakeWhile(s => s.StartsWith('+')).Select(s => s[1..]);
    using var data = JsonDocument.Parse(string.Join('\n', records));
    var npcs = data.RootElement.GetProperty("npcs");
    var npc = npcs.GetProperty(CardsActivityRules.Handler.ToString());
    Verify(npcs.EnumerateObject().Count() == 139 && npc.GetProperty("regional").GetBoolean() &&
        npc.GetProperty("fixed").EnumerateArray().Select(x => x.GetInt32()).SequenceEqual(CardsActivityRules.Opponent.ToArray()) &&
        npc.GetProperty("variable").GetArrayLength() == 0 &&
        npc.GetProperty("rules").EnumerateArray().Select(x => x.GetInt32()).SequenceEqual(new[] { 2 }),
        "cards source, instructor fixed hand, open rule and unresolved region");
    var ordered = npcs.GetProperty(CardsActivityRules.OrderedHandler.ToString());
    Verify(ordered.GetProperty("regional").GetBoolean() &&
        ordered.GetProperty("fixed").EnumerateArray().Select(x => x.GetInt32()).SequenceEqual(CardsActivityRules.OrderedOpponent.ToArray()) &&
        ordered.GetProperty("variable").GetArrayLength() == 0 &&
        ordered.GetProperty("rules").EnumerateArray().Select(x => x.GetInt32()).SequenceEqual(new[] { 8 }),
        "cards source, second standing NPC with ordered fixed hand");

    var starters = CardsActivityRules.Starter.ToArray().ToHashSet();
    var found = new HashSet<int>();
    foreach (var line in File.ReadLines(Path.Combine(args[0], "data/original-client/items/items.json")))
    {
        if (!line.Contains("\"ui\":86,", StringComparison.Ordinal)) continue;
        using var item = JsonDocument.Parse(line.Trim().TrimEnd(','));
        int card = item.RootElement.GetProperty("id").GetInt32() - 9771;
        if (starters.Contains(card) && item.RootElement.GetProperty("action").GetInt32() == 531 + card)
            found.Add(card);
    }
    Verify(found.SetEquals(starters), "cards source, five fixed item-action ids");
    CardsActivity.SelfTest(args[0], args[1], Verify);
}
catch (Exception ex)
{
    Verify(false, "cards evidence check " + ex.GetType().Name);
}
Console.WriteLine($"Cards {count - failed}/{count}");
return count > 0 && failed == 0 ? 0 : 1;
