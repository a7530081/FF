using System.Diagnostics;
using System.Text;
using Reimagined.OriginalFront;

internal static class Program
{
    private delegate void Flush(List<string> queue, object gate, Stream? output);

    // Reproduce the host loop and its separately compiled Drain, including idle polls.
    private static List<string> Drain(List<string> queue, object gate)
    {
        lock (gate)
        {
            var copy = queue.ToList();
            queue.Clear();
            return copy;
        }
    }

    private static void Original(List<string> queue, object gate, Stream? output)
    {
        var lines = Drain(queue, gate);
        if (output != null && lines.Count > 0)
            output.Write(Encoding.UTF8.GetBytes(string.Join("\n", lines) + "\n"));
    }

    private sealed class Probe(object gate, List<string> queue) : MemoryStream
    {
        public int Writes { get; private set; }
        public bool Fail { get; set; }

        public override void Write(byte[] bytes, int start, int length)
        {
            if (Monitor.IsEntered(gate)) throw new InvalidDataException("Write under producer lock");
            Writes++;
            if (Fail)
            {
                lock (gate) queue.Add("next");
                throw new IOException("synthetic write failure");
            }
            base.Write(bytes, start, length);
        }
    }

    private static void CheckRetry(Flush candidate)
    {
        object gate = new();
        var queue = new List<string> { "lost", "中", "\uD800" };
        using var actual = new Probe(gate, queue) { Fail = true };
        try
        {
            candidate(queue, gate, actual);
            throw new InvalidDataException("Output exception was swallowed");
        }
        catch (IOException ex) when (ex.Message == "synthetic write failure") { }
        if (queue is not ["next"]) throw new InvalidDataException("Next batch lost or previous replayed");
        actual.Fail = false;
        candidate(queue, gate, actual);
        queue.AddRange(new[] { "中文", "🌏", "", "\uDC00" });
        candidate(queue, gate, actual);
        if (queue.Count != 0 || actual.Writes != 3 ||
            !actual.ToArray().AsSpan().SequenceEqual(Encoding.UTF8.GetBytes("next\n中文\n🌏\n\n\uDC00\n")))
            throw new InvalidDataException("Cross-batch write mismatch");
    }

    private static void Check(Flush candidate, string[] lines, string name)
    {
        var queue = lines.ToList();
        var gate = new object();
        using var expected = new MemoryStream();
        using var actual = new Probe(gate, queue);
        Original(queue, gate, expected);
        queue.AddRange(lines);
        candidate(queue, gate, actual);
        if (queue.Count != 0 || !actual.GetBuffer().AsSpan(0, (int)actual.Length)
                .SequenceEqual(expected.GetBuffer().AsSpan(0, (int)expected.Length)))
            throw new InvalidDataException("Batch differs: " + name);
        candidate(queue, gate, actual);
        if (actual.Length != expected.Length || actual.Writes != (lines.Length > 0 ? 1 : 0))
            throw new InvalidDataException("Idle flush emitted bytes: " + name);
    }

    private static (double ns, double bytes) Measure(Flush flush, string[] lines, int count)
    {
        var queue = new List<string>(lines.Length);
        var gate = new object();
        var sink = Stream.Null;
        long startBytes = GC.GetAllocatedBytesForCurrentThread();
        long start = Stopwatch.GetTimestamp();
        for (int i = 0; i < count; i++)
        {
            queue.AddRange(lines);
            flush(queue, gate, sink);
        }
        long ticks = Stopwatch.GetTimestamp() - start;
        long bytes = GC.GetAllocatedBytesForCurrentThread() - startBytes;
        if (queue.Count != 0) throw new InvalidDataException("Flush did not drain queue");
        return (ticks * (1e9 / Stopwatch.Frequency) / count, (double)bytes / count);
    }

    private static void Main()
    {
        var cases = new (string name, string[] lines, int count)[]
        {
            ("idle", [], 200_000),
            ("one", ["{\"type\":\"pos\",\"x\":123.4,\"y\":456.7}"], 60_000),
            ("batch64", Enumerable.Range(0,64).Select(i => "{\"type\":\"event\",\"n\":" + i + "}").ToArray(), 3_000),
            ("utf8", ["{\"msg\":\"繁體中文🌏\"}", "{\"text\":\"😃\\n測試\\\"\"}"], 30_000),
            ("large", ["{\"text\":\"" + new string('界', 65_536) + "🌏\"}"], 48)
        };
        var writer = new BatchWriter();
        foreach (var item in cases) Check(writer.Flush, item.lines, item.name);
        var discard = new List<string> { "never send" };
        writer.Flush(discard, new object(), null);
        if (discard.Count != 0) throw new InvalidDataException("Disconnected queue retained");
        Check(writer.Flush, ["", "a\r\nb", "", "尾端\n", ""], "literal newlines");
        Check(writer.Flush, ["\uD800", "\uDC00"], "isolated surrogates");
        Check(writer.Flush, [new string('界', 128 * 1024 - 1), ""], "scratch boundary");
        Check(writer.Flush, ["", new string('a', 128 * 1024)], "past scratch boundary");
        Check(writer.Flush, [""], "empty single");
        Check(writer.Flush, ["", "", ""], "empty multiple");
        Check(writer.Flush, [new string('界', 360_000), "中文🌏", "\uD800", "\uDC00"], "oversize");
        Check(writer.Flush, Enumerable.Repeat("a", 8193).ToArray(), "oversize queue");
        Check(writer.Flush, ["after reuse"], "small after large");
        CheckRetry(writer.Flush);
        var oneBatch = new List<string> { "discarded", "discarded again" };
        writer.Flush(oneBatch, new object(), null);
        Check(writer.Flush, ["fresh stream", "值"], "reconnect");
        Console.WriteLine("PASS byte equality, idle, disconnect, newline, oversize, one write, exception recovery, reuse");
        Console.WriteLine("Stream.Null | median of 7 | ns/batch old->new | allocated B/batch old->new");
        foreach (var (name, lines, count) in cases)
        {
            Flush candidate = new BatchWriter().Flush;
            Flush original = Original;
            int warm = Math.Max(4, count / 4);
            Measure(original, lines, warm);
            Measure(candidate, lines, warm);
            var oldRuns = new (double ns, double bytes)[7];
            var newRuns = new (double ns, double bytes)[7];
            for (int i = 0; i < oldRuns.Length; i++)
            {
                if ((i & 1) == 0) oldRuns[i] = Measure(original, lines, count);
                newRuns[i] = Measure(candidate, lines, count);
                if ((i & 1) != 0) oldRuns[i] = Measure(original, lines, count);
            }
            static double Median(IEnumerable<double> values) => values.Order().ElementAt(3);
            var ns1 = Median(oldRuns.Select(x => x.ns));
            var ns2 = Median(newRuns.Select(x => x.ns));
            var b1 = Median(oldRuns.Select(x => x.bytes));
            var b2 = Median(newRuns.Select(x => x.bytes));
            Console.WriteLine(FormattableString.Invariant($"{name,-8} {ns1,10:F1}->{ns2,10:F1} {b1,9:F1}->{b2,9:F1}"));
        }
    }
}
