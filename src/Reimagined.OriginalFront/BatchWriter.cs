using System.Text;

namespace Reimagined.OriginalFront;

// One consumer per connection loop. Producers only touch outbox while holding gate.
internal sealed class BatchWriter
{
    private readonly List<string> pending = new();
    private byte[] buffer = new byte[4096];
    private char[] joined = new char[2048];

    public void Flush(List<string> outbox, object gate, Stream? destination)
    {
        lock (gate)
        {
            if (outbox.Count == 0) return;
            if (destination != null) pending.AddRange(outbox);
            outbox.Clear();
        }
        if (destination == null) return;
        try
        {
            var lines = System.Runtime.InteropServices.CollectionsMarshal.AsSpan(pending);
            if (lines.Length == 1) Write(destination, lines[0].AsSpan());
            else WriteBatch(destination, lines);
        }
        finally
        {
            pending.Clear();
            if (pending.Capacity > 8192) pending.Capacity = 0;
        }
    }

    // Avoid short-lived joined strings. Combine only modest batches in a reusable
    // UTF-16 scratch area, then let the UTF-8 encoder handle them in one pass.
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.AggressiveOptimization)]
    private void WriteBatch(Stream destination, ReadOnlySpan<string> lines)
    {
        int length = lines.Length - 1;
        foreach (string line in lines) length = checked(length + line.AsSpan().Length);
        if (length > 128 * 1024)
        {
            // Very large batches need one output buffer, but no second large scratch array.
            // Newlines keep isolated surrogate halves from forming a pair across records.
            var bytes = GetBuffer(length);
            int written = 0;
            foreach (string line in lines)
            {
                written += Encoding.UTF8.GetBytes(line.AsSpan(), bytes.AsSpan(written));
                bytes[written++] = (byte)'\n';
            }
            destination.Write(bytes, 0, written);
            return;
        }
        if (length > joined.Length) joined = new char[Math.Min(128 * 1024, Math.Max(length, joined.Length * 2))];
        var scratch = joined;
        var first = lines[0].AsSpan();
        first.CopyTo(scratch);
        int offset = first.Length;
        foreach (string line in lines[1..])
        {
            scratch[offset++] = '\n';
            var part = line.AsSpan();
            part.CopyTo(scratch.AsSpan(offset));
            offset += part.Length;
        }
        Write(destination, scratch.AsSpan(0, offset));
    }

    private byte[] GetBuffer(int length)
    {
        int max = checked(Encoding.UTF8.GetMaxByteCount(length) + 1);
        if (max <= buffer.Length) return buffer;
        if (max > 1024 * 1024) return new byte[max];
        return buffer = new byte[max];
    }

    private void Write(Stream destination, ReadOnlySpan<char> text)
    {
        var bytes = GetBuffer(text.Length);
        int written = Encoding.UTF8.GetBytes(text, bytes);
        bytes[written++] = (byte)'\n';
        destination.Write(bytes, 0, written);
    }
}
