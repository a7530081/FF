using System.Text;

namespace Reimagined.OriginalFront;

// One consumer per connection loop. Producers only touch outbox while holding gate.
internal sealed class BatchWriter
{
    private readonly List<string> pending = new();
    private byte[] buffer = new byte[4096];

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
            if (lines.Length == 1)
            {
                Write(destination, lines[0].AsSpan());
                return;
            }
            Write(destination, string.Join('\n', pending).AsSpan());
        }
        finally
        {
            pending.Clear();
            if (pending.Capacity > 8192) pending.Capacity = 0;
        }
    }
    private void Write(Stream stream, ReadOnlySpan<char> text)
    {
        int max = checked(Encoding.UTF8.GetMaxByteCount(text.Length) + 1);
        var bytes = max <= buffer.Length ? buffer :
            max > 1024 * 1024 ? new byte[max] : buffer = new byte[max];
        int n = Encoding.UTF8.GetBytes(text, bytes);
        bytes[n++] = (byte)'\n';
        stream.Write(bytes, 0, n);
    }
}
