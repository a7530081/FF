using System.Numerics;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record CardsFace(int Card, int Up, int Down, int Left, int Right);
public sealed record CardsItemPreview(int Item, int Card);
public sealed record CardsPiece(int Owner, int Card);
public sealed record CardsPractice(string Id, int First, int[] Order, int[] Choices, int Handler = CardsActivityRules.Handler);
public sealed record CardsTable(int Handler, int Target, int Rule);
public sealed record CardsBoard(string Id, int First, int[] Hand, int?[] Opponent, CardsPiece?[] Cells,
    int PlayerScore, int OpponentScore, string? Finish, int Handler, int Rule);

// No item-use, card unlock or MGP rule lives here. Both standing NPCs have
// fixed hands in the supplied deal evidence. No regional rule is assumed.
public sealed class CardsActivityRules
{
    public const int Handler = 2293771, Instructor = 1011060, Instance = 5581206;
    public const int OrderedHandler = 2293801, OrderedNpc = 1012060, OrderedTarget = 5814139;
    public static ReadOnlySpan<int> Starter => [1, 3, 6, 7, 10];
    public static ReadOnlySpan<int> Opponent => [13, 7, 2, 5, 4];
    public static ReadOnlySpan<int> OrderedOpponent => [63, 86, 65, 93, 96];
    private readonly Dictionary<int, (string Name, CardsFace Face)> faces = [];
    private readonly ConditionalWeakTable<ItemCatalog, Dictionary<int, int>> itemPreviews = new();
    public int Count => faces.Count;
    public Vector3 Desk { get; }
    public Vector3 OrderedDesk { get; }
    internal CardsTable? TableAt(int territory, Vector3 feet) => territory switch
    {
        144 when Vector3.DistanceSquared(feet, Desk) <= 16f => new(Handler, Instance, 2),
        401 when Vector3.DistanceSquared(feet, OrderedDesk) <= 16f => new(OrderedHandler, OrderedTarget, 8),
        _ => null
    };
    public CardsFace? Face(int id) => faces.GetValueOrDefault(id).Face;
    internal bool StarterItem(int card, ItemRow? item) =>
        Starter.Contains(card) && item is { Ui: 86, IconId: 27662 } && item.Id == 9771 + card &&
        item.Name == "九宮幻卡：" + faces[card].Name;

    // Ui 86 and a one-to-one, ordinal TC item-name match allow a physical
    // preview. They never establish use, registration, card level or rarity.
    internal IReadOnlyDictionary<int, int> ItemPreviews(ItemCatalog items) => itemPreviews.GetValue(items, source =>
    {
        var names = faces.GroupBy(x => "九宮幻卡：" + x.Value.Name, StringComparer.Ordinal)
            .Where(g => g.Count() == 1).ToDictionary(g => g.Key, g => g.Single().Key, StringComparer.Ordinal);
        return source.Rows.Values.Where(i => i.Ui == 86).GroupBy(i => i.Name, StringComparer.Ordinal)
            .Where(g => g.Count() == 1 && names.ContainsKey(g.Key))
            .ToDictionary(g => g.Single().Id, g => names[g.Key]);
    });

    public CardsActivityRules(string project)
    {
        using var cards = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "tools/gold_saucer/catalog.json")));
        foreach (var row in cards.RootElement.GetProperty("cards").EnumerateObject())
        {
            string? name = row.Value.GetProperty("name").GetString();
            var n = row.Value.GetProperty("sides").EnumerateArray().Select(x => x.GetInt32()).ToArray();
            if (!int.TryParse(row.Name, out int id) || id <= 0 || string.IsNullOrWhiteSpace(name) ||
                n.Length != 4 || n.Any(k => k is < 1 or > 10) ||
                !faces.TryAdd(id, (name, new CardsFace(id, n[0], n[1], n[2], n[3]))))
                throw new InvalidDataException("cards-face");
        }
        // A saved transcript must replay against the same card sides after a restart.
        string numeric = string.Join('|', faces.OrderBy(k => k.Key).Select(pair =>
        {
            var f = pair.Value.Face;
            return FormattableString.Invariant($"{f.Card}={f.Up},{f.Down},{f.Left},{f.Right}");
        }));
        if (Count != 449 || Starter.ToArray().Concat(Opponent.ToArray()).Concat(OrderedOpponent.ToArray()).Any(k => Face(k) == null) ||
            Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(numeric))) !=
            "CE6B6F758B283495D14AC0281A8A253DACEF6499F9E5D837DD6EAA8942CC6118")
            throw new InvalidDataException("cards-catalog");

        using var quests = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/items/quest-rewards.json")));
        var intro = quests.RootElement.GetProperty("quests").EnumerateArray().Single(x => x.GetProperty("quest").GetInt32() == 65973);
        var rewards = intro.GetProperty("fixed").EnumerateArray().ToArray();
        if (intro.GetProperty("issuerEnpc").GetInt32() != Instructor ||
            intro.GetProperty("options").GetArrayLength() != 0 ||
            rewards.Any(x => x.GetProperty("hq").GetBoolean() || x.GetProperty("qty").GetInt32() != 1) ||
            !rewards.Select(x => x.GetProperty("item").GetInt32()).SequenceEqual(Starter.ToArray().Select(id => 9771 + id)))
            throw new InvalidDataException("cards-grants");

        Desk = ReadTable(project, 144, Instructor, Instance, Handler);
        OrderedDesk = ReadTable(project, 401, OrderedNpc, OrderedTarget, OrderedHandler);
    }

    private static Vector3 ReadTable(string project, int territory, int npcId, int instance, int handler)
    {
        using var zone = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, $"data/original-client/npcs/{territory}.json")));
        var npc = zone.RootElement.GetProperty("npcs").EnumerateArray().Single(x => x.GetProperty("instanceId").GetInt32() == instance);
        var p = npc.GetProperty("position").EnumerateArray().Select(x => x.GetSingle()).ToArray();
        if (npc.GetProperty("enpcBaseId").GetInt32() != npcId ||
            npc.GetProperty("levelRow").GetProperty("territory").GetInt32() != territory ||
            npc.GetProperty("spawn").GetProperty("policy").GetString() != "standing" ||
            !npc.GetProperty("handlers").EnumerateArray().Any(x => x.GetProperty("kind").GetString() == "TripleTriad" &&
                x.GetProperty("handlerId").GetInt32() == handler) ||
            p.Length != 3 || !p.All(float.IsFinite))
            throw new InvalidDataException("cards-instructor");
        return new(p[0], p[1], p[2]);
    }

    // cards-tickets/deck-editor/editor.patch. Unknown ownership/rarity cannot be
    // satisfied by a matching item, a display icon, or an array from the caller.
    public static string[] DeckErrors(int[] slots, IReadOnlySet<int>? collection, IReadOnlyDictionary<int, int>? ranks)
    {
        var errors = new List<string>(4);
        if (slots.Length != 5) errors.Add("count");
        if (collection == null) errors.Add("collection-open");
        else if (!slots.All(collection.Contains)) errors.Add("uncollected");
        if (slots.Distinct().Count() != slots.Length) errors.Add("duplicate");
        if (ranks == null || slots.Any(x => ranks.GetValueOrDefault(x) is < 1 or > 5)) errors.Add("rarity-open");
        else if (slots.Count(x => ranks[x] == 5) > 1 || slots.Count(x => ranks[x] >= 4) > 2) errors.Add("rarity");
        return [.. errors];
    }

    // tools/gold_saucer/saucer.py BasicMatch. The only action history retained
    // is the human's shrinking-hand slot * 9 + cell. The server replays every AI
    // move, capture and score, including the single unplayed card on move nine.
    public CardsBoard Replay(CardsPractice game)
    {
        if (!Guid.TryParseExact(game.Id, "N", out _) || game.First is not (0 or 1) || game.Handler is not (Handler or OrderedHandler) ||
            game.Order is not { Length: 5 } || !game.Order.Order().SequenceEqual(Starter.ToArray()) ||
            game.Choices == null || game.Choices.Length > 5 - game.First)
            throw new RuleException("cards-invalid-match", "Invalid practice state");

        bool ordered = game.Handler == OrderedHandler;
        List<int>[] hands = [[.. game.Order], ordered ? [.. OrderedOpponent] : [.. Opponent]];
        var cells = new CardsPiece?[9];
        int turn = game.First, placed = 0;
        int Captures(int card, int cell, bool apply)
        {
            var current = faces[card].Face;
            int count = 0;
            void Compare(int adjacent, int n, Func<CardsFace, int> opposing)
            {
                if (cells[adjacent] is not { } other || other.Owner == turn || n <= opposing(faces[other.Card].Face)) return;
                ++count;
                if (apply) cells[adjacent] = other with { Owner = turn };
            }
            if (cell >= 3) Compare(cell - 3, current.Up, x => x.Down);
            if (cell < 6) Compare(cell + 3, current.Down, x => x.Up);
            if (cell % 3 != 0) Compare(cell - 1, current.Left, x => x.Right);
            if (cell % 3 != 2) Compare(cell + 1, current.Right, x => x.Left);
            return count;
        }

        void Play(int slot, int cell)
        {
            var hand = hands[turn];
            if (ordered && slot != 0) throw new RuleException("cards-ordered", "First remaining slot required");
            if ((uint)slot >= hand.Count || (uint)cell >= 9 || cells[cell] != null)
                throw new RuleException("cards-invalid-move", "Illegal hand slot or cell");
            int card = hand[slot];
            Captures(card, cell, true);
            cells[cell] = new(turn, card);
            hand.RemoveAt(slot);
            turn = 1 - turn;
            placed++;
        }

        void Respond()
        {
            if (turn == 0 || placed == 9) return;
            int slot = 0, target = 0, best = -1;
            // cards-tickets/cards_tickets.py SpecialMatch.solo_move restricts
            // both sides to slot zero under rule 8 and breaks ties by cell.
            for (int s = 0; s < (ordered ? 1 : hands[1].Count); ++s)
            for (int p = 0; p < cells.Length; ++p)
            {
                if (cells[p] != null) continue;
                int n = Captures(hands[1][s], p, false);
                if (n > best) (slot, target, best) = (s, p, n);
            }
            Play(slot, target);
        }

        Respond();
        foreach (int move in game.Choices)
        {
            Play(move / 9, move % 9);
            Respond();
        }
        int mine = hands[0].Count + cells.Count(x => x?.Owner == 0);
        int theirs = hands[1].Count + cells.Count(x => x?.Owner == 1);
        int?[] visible = hands[1].Select(card => ordered ? (int?)null : card).ToArray();
        return new(game.Id, game.First, [.. hands[0]], visible, cells, mine, theirs,
            placed < 9 ? null : mine == theirs ? "draw" : mine > theirs ? "win" : "loss", game.Handler, ordered ? 8 : 2);
    }
}
