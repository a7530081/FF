using System.Security.Cryptography;

namespace Reimagined.OriginalFront;

internal sealed partial class SaucerGamesActivity
{
    // Port of gold-saucer/activities/mahjong/{,solo-hand/}rules.patch. Physical
    // tiles are private local IDs, never UI or packet numbers. No points or stakes.
    private sealed class Hand
    {
        private readonly List<int>[] hands = [[], [], [], []];
        private readonly List<int>[] discards = [[], [], [], []];
        private readonly int[] wall;
        private int next = 52;
        private readonly Action<string, int, int>? trace;
        internal string? Outcome { get; private set; }
        internal int? Winner { get; private set; }
        internal string[] Forms { get; private set; } = [];
        internal int Remaining => 122 - next; // last fourteen tiles are reserved
        internal bool CanDrawWin => Outcome == null && Shapes(hands[0]).Length > 0;
        internal int TestChoice() => Choose(hands[0]);

        internal Hand(int[] order, Action<string, int, int>? trace = null)
        {
            if (order.Length != 136 || order.Any(tile => tile is < 0 or > 135) || order.Distinct().Count() != 136)
                throw new InvalidDataException("invalid-wall");
            this.trace = trace;
            wall = (int[])order.Clone();
            for (int pos = 0; pos < 48; ++pos)
                hands[pos / 4 % 4].Add(wall[pos]);
            for (int seat = 0; seat < 4; ++seat)
                hands[seat].Add(wall[48 + seat]);
            Draw(0);
        }

        internal static int[] Shuffle()
        {
            var order = Enumerable.Range(0, 136).ToArray();
            for (int i = order.Length - 1; i > 0; i--)
            {
                var j = RandomNumberGenerator.GetInt32(i + 1);
                (order[i], order[j]) = (order[j], order[i]);
            }
            return order;
        }

        // Materialize fresh snapshots, never expose an opponent's concealed tiles or the wall.
        internal object View() => new
        {
            tiles = hands[0].ToArray(),
            discards = discards.Select(p => p.ToArray()).ToArray(),
            remaining = Remaining,
            canTsumo = CanDrawWin,
            outcome = Outcome,
            winner = Winner,
            shapes = (string[])Forms.Clone()
        };

        private void Draw(int seat)
        {
            if (Remaining == 0) { Outcome = "exhaustive-draw"; return; }
            var tile = wall[next++];
            hands[seat].Add(tile);
            trace?.Invoke("draw", seat, tile);
        }

        internal bool Tsumo() => TryWin(0);

        private bool TryWin(int seat)
        {
            if (Outcome != null) return false;
            var forms = Shapes(hands[seat]);
            if (forms.Length == 0) return false;
            Outcome = "closed-self-draw";
            Winner = seat;
            Forms = forms;
            trace?.Invoke("tsumo", seat, hands[seat][^1]);
            return true;
        }

        internal bool Discard(int tile)
        {
            if (Outcome != null || !hands[0].Contains(tile)) return false;
            Drop(0, tile);
            for (int seat = 1; seat < 4 && Outcome == null; seat++)
            {
                Draw(seat);
                if (Outcome == null && !TryWin(seat))
                    Drop(seat, Choose(hands[seat]));
            }
            if (Outcome == null) Draw(0);
            return true;
        }

        private void Drop(int seat, int tile)
        {
            if (!hands[seat].Remove(tile)) throw new InvalidDataException("invalid-discard");
            discards[seat].Add(tile);
            trace?.Invoke("discard", seat, tile);
            if (discards.All(p => p.Count == 1) && discards[0][0] / 4 is >= 27 and <= 30 &&
                discards.All(p => p[0] / 4 == discards[0][0] / 4))
                Outcome = "four-identical-first-winds";
        }

        // This policy in the supplied replay is an estimate shared by the three tables.
        // It uses only the acting seat's hand.
        private static int Choose(List<int> hand)
        {
            (int Keep, int Tile) Key(int tile)
            {
                int face = tile / 4, keep = -4;
                foreach (var other in hand)
                {
                    var otherFace = other / 4;
                    if (otherFace == face) keep += 4;
                    else if (face < 27 && otherFace / 9 == face / 9)
                        keep += Math.Max(0, 3 - Math.Abs(otherFace - face));
                }
                return (keep, tile);
            }
            return hand.MinBy(Key);
        }

        internal static string[] Shapes(IReadOnlyCollection<int> tiles)
        {
            if (tiles.Count != 14) return [];
            Span<int> counts = stackalloc int[34];
            counts.Clear();
            foreach (var tile in tiles)
            {
                if (tile is < 0 or > 135 || ++counts[tile / 4] > 4) return [];
            }
            var forms = new List<string>(2);
            if (counts.Count(2) == 7) forms.Add("七對子");
            ReadOnlySpan<int> orphans = [0, 8, 9, 17, 18, 26, 27, 28, 29, 30, 31, 32, 33];
            bool all = counts.Count(0) == 21;
            foreach (var face in orphans) all &= counts[face] > 0;
            if (all) forms.Add("國士無雙");
            for (int i = 0; i < counts.Length; i++)
            {
                if (counts[i] < 2) continue;
                counts[i] -= 2;
                if (Melds(counts)) { forms.Insert(0, "standard-shape"); break; }
                counts[i] += 2;
            }
            return forms.ToArray();
        }

        private static bool Melds(Span<int> counts)
        {
            int i = 0;
            while (i < counts.Length && counts[i] == 0) i++;
            if (i == counts.Length) return true;
            if (counts[i] >= 3)
            {
                counts[i] -= 3;
                if (Melds(counts)) return true;
                counts[i] += 3;
            }
            if (i >= 27 || i % 9 > 6 || counts[i + 1] == 0 || counts[i + 2] == 0) return false;
            counts[i]--; counts[i + 1]--; counts[i + 2]--;
            bool ok = Melds(counts);
            counts[i]++; counts[i + 1]++; counts[i + 2]++;
            return ok;
        }

        internal bool Conserved() => hands.Concat(discards).SelectMany(h => h)
            .Concat(wall.Skip(next)).Order().SequenceEqual(Enumerable.Range(0, 136));
    }
}
