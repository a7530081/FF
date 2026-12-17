using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json.Serialization;

namespace Reimagined.Runs;

public sealed partial class Career
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public CardsActivityState? ClientCards { get; set; }
}

public sealed record CardsActivityState(long Revision, int[] Draft, CardsPractice? Practice);
public sealed record CardsActivityView(long Revision, int CatalogCount, int PreviewCount, CardsItemPreview[] HeldItemPreviews,
    bool IntroPaid, int[] HeldStarterCards,
    int[] Draft, string[] DeckErrors, CardsBoard? Practice, CardsFace? Face, CardsTable? Table, string? PracticeBlocked);

public sealed partial class RunService
{
    private static string? CardsBlocked(Career c, int held, CardsTable? table, CardsBoard? match)
    {
        if (!PaidCardsIntro(c)) return "cards-intro-unverified";
        if (held != 5) return "cards-starter-items";
        if (table == null || (match is { Finish: null } && match.Handler != table.Handler))
            return "cards-instructor-range";
        if (c.ClientSaucer is { Arcade: not null } or { TicketId: not null }) return "saucer-busy";
        return null;
    }

    private static bool PaidCardsIntro(Career c) => SaucerUnlocked(c) && c.RewardedQuestIds.Contains(65970) &&
        c.ClientQuests!.Completed.Contains(65973) && c.RewardedQuestIds.Contains(65973);

    // A physical NQ starter in a live bag is evidence for a practice hand only.
    // Never auto-register, consume, infer rarity from the icon, or expose a reward operation.
    private CardsActivityView CardsSnapshot(Career c, CardsActivityRules rules, CardsActivityState s,
        int territory, Vector3 feet, int? inspect = null)
    {
        if (s.Revision < 0 || s.Draft is not { Length: <= 5 } || s.Draft.Any(id => rules.Face(id) == null))
            throw Error("cards-invalid-state");
        if (items == null) throw Error("cards-items-unverified");
        var previews = rules.ItemPreviews(items);
        var bag = c.ClientInventory?.All().Where(p => InvContainers.IsBag(p.Container) &&
            p.Slot is >= 0 and < InvContainers.BagSize && !p.Stack.Hq && p.Stack.Quantity > 0 &&
            previews.ContainsKey(p.Stack.ItemId) && p.Stack.Quantity <= items.Find(p.Stack.ItemId)!.Stack)
            .Select(x => x.Stack.ItemId).Distinct().Order().ToArray() ?? [];
        var held = new List<int>(5);
        foreach (int card in CardsActivityRules.Starter)
        {
            int item = 9771 + card;
            if (!rules.StarterItem(card, items.Find(item)) || previews.GetValueOrDefault(item) != card)
                throw Error("cards-items-unverified");
            if (bag.Contains(item)) held.Add(card);
        }
        var face = inspect is int id ? rules.Face(id) ?? throw Error("cards-unknown-card") : null;
        var board = s.Practice == null ? null : rules.Replay(s.Practice);
        var table = rules.TableAt(territory, feet);
        return new(s.Revision, rules.Count, previews.Count,
            bag.Select(item => new CardsItemPreview(item, previews[item])).ToArray(),
            PaidCardsIntro(c), [.. held], [.. s.Draft],
            CardsActivityRules.DeckErrors(s.Draft, null, null), board, face, table, CardsBlocked(c, held.Count, table, board));
    }

    public CardsActivityView CardsSync(Operation op, CardsActivityRules rules, int territory, Vector3 feet, int? card = null) =>
        store.Read(state =>
        {
            var c = Own(state, op);
            RequireOutsideRunOrField(state, c);
            return CardsSnapshot(c, rules, c.ClientCards ?? new(0, [], null), territory, feet, card);
        });

    public CardsActivityView CardsChange(Operation op, CardsActivityRules rules, int territory, Vector3 feet,
        long revision, string command, int[]? order = null, bool confirm = false,
        string? id = null, int slot = -1, int cell = -1, int handler = 0, int target = 0)
    {
        var requested = order?.ToArray();
        return store.Mutate(op, new { kind = "cards", op.CharacterId, command, revision, requested, confirm, id, slot, cell, handler, target }, state =>
        {
            var c = Own(state, op);
            RequireOutsideRunOrField(state, c);
            var s = c.ClientCards ?? new(0, [], null);
            if (s.Revision != revision || revision == long.MaxValue) throw Error("cards-stale-revision");
            var before = CardsSnapshot(c, rules, s, territory, feet);
            var active = before.Practice is { Finish: null };
            var match = s.Practice;
            var draft = s.Draft;

            switch (command)
            {
                case "save":
                    if (!before.IntroPaid) throw Error("cards-intro-unverified");
                    if (active) throw Error("cards-practice-active");
                    if (requested is not { Length: <= 5 } || requested.Any(card => rules.Face(card) == null))
                        throw Error("cards-invalid-deck");
                    if (!confirm && CardsActivityRules.DeckErrors(requested, null, null).Length != 0)
                        throw Error("cards-confirm-draft");
                    draft = requested;
                    break;
                case "practice":
                    if (active) throw Error("cards-practice-active");
                    if (before.PracticeBlocked != null) throw Error(before.PracticeBlocked);
                    if (before.Table == null || before.Table.Handler != handler || before.Table.Target != target)
                        throw Error("cards-instructor");
                    var deck = requested ?? CardsActivityRules.Starter.ToArray();
                    if (deck.Length != 5 || !deck.Order().SequenceEqual(before.HeldStarterCards))
                        throw Error("cards-starter-order");
                    match = new(Guid.NewGuid().ToString("N"), RandomNumberGenerator.GetInt32(2), deck, [], before.Table.Handler);
                    break;
                case "play":
                case "retire":
                    if (!active || match == null || id != match.Id) throw Error("cards-no-such-practice");
                    if (command == "retire")
                    {
                        // Allow cleanup even after leaving the room or losing the item.
                        match = null;
                        break;
                    }
                    if (before.PracticeBlocked != null) throw Error(before.PracticeBlocked);
                    if (slot is < 0 or > 4 || cell is < 0 or > 8) throw Error("cards-invalid-move");
                    match = match with { Choices = [.. match.Choices, slot * 9 + cell] };
                    break;
                default:
                    throw Error("cards-unknown-operation");
            }

            // Replaying the proposed move also validates empty cell, remaining hand
            // and turn before touching Career. No client score or AI choice is input.
            var next = new CardsActivityState(s.Revision + 1, draft, match);
            var view = CardsSnapshot(c, rules, next, territory, feet);
            c.ClientCards = next;
            return view;
        });
    }
}
