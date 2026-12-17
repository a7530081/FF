using System.Buffers;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront;

/// <summary>Bounded local JSON line reader. Keep each byte until the entire UTF-8 line is present.</summary>
internal sealed class LocalJsonLines(Action<JsonObject> dispatch, Action<string> reject)
{
    internal const int Limit = 1024 * 1024;
    private readonly ArrayBufferWriter<byte> pending = new(1024);
    private static readonly UTF8Encoding Strict = new(false, true);
    private bool dropping;

    public void Reset()
    {
        pending.Clear();
        dropping = false;
    }

    public void Push(ReadOnlySpan<byte> input)
    {
        while (!input.IsEmpty)
        {
            int end = input.IndexOf((byte)'\n');
            var part = end < 0 ? input : input[..end];
            if (!dropping)
            {
                if (part.Length > Limit - pending.WrittenCount)
                {
                    pending.Clear();
                    dropping = true;
                    reject("oversize");
                }
                else if (end >= 0 && pending.WrittenCount == 0)
                {
                    Parse(part);
                }
                else
                {
                    pending.Write(part);
                    if (end >= 0)
                    {
                        try { Parse(pending.WrittenSpan); }
                        finally { pending.Clear(); }
                    }
                }
            }
            if (end < 0) return;
            dropping = false;
            input = input[(end + 1)..];
        }
    }

    private void Parse(ReadOnlySpan<byte> line)
    {
        if (!line.IsEmpty && line[^1] == (byte)'\r') line = line[..^1];
        if (line.IsEmpty) return;
        JsonObject message;
        try
        {
            // Validate the complete line, including lazy JSON string fields, before dispatch.
            _ = Strict.GetCharCount(line);
            if (JsonNode.Parse(line) is not JsonObject node ||
                node["type"] is not JsonValue type || !type.TryGetValue<string>(out var name) ||
                string.IsNullOrWhiteSpace(name) || name.Length > 100)
            {
                reject("shape");
                return;
            }
            message = node;
        }
        catch (Exception e) when (e is JsonException or ArgumentException or InvalidOperationException or FormatException)
        {
            reject("malformed");
            return;
        }
        // Handler failures are different from malformed JSON. The caller owns its shutdown path.
        dispatch(message);
    }

    internal static void SelfTest(Action<bool, string> check)
    {
        const string first = "{\"type\":\"local\",\"text\":\"測試　❄\U0001F600\"}\r\n";
        const string second = "{\"type\":\"b\"}\n";
        var bytes = Encoding.UTF8.GetBytes(first + second);
        var got = new List<string>();
        var invalid = new List<string>();
        var reader = new LocalJsonLines(m => got.Add((string?)m["text"] ?? (string)m["type"]!), invalid.Add);
        bool Matches() => got.SequenceEqual(new[] { "測試　❄\U0001F600", "b" });
        bool splits = true;
        for (int split = 0; split <= bytes.Length; ++split)
        {
            reader.Reset();
            got.Clear();
            reader.Push(bytes.AsSpan(0, split));
            reader.Push(bytes.AsSpan(split));
            splits &= Matches() && invalid.Count == 0;
        }
        check(splits, "local input keeps UTF-8 text across every single split including CRLF");
        got.Clear();
        foreach (byte value in bytes) reader.Push(new[] { value });
        check(Matches() && invalid.Count == 0, "local input decodes byte-at-a-time streams");
        got.Clear();
        reader.Push("\r\n\nnull\n[]\n{bad}\n{\"type\":1}\n{\"type\":\"\"}\n{\"type\":\"a\",\"type\":\"b\"}\n"u8);
        reader.Push("{\"type\":\"utf8\",\"text\":\""u8);
        reader.Push(new byte[] { 0xF0, 0x80 });
        reader.Push("\"}\n"u8);
        reader.Push(bytes);
        check(Matches() && invalid.Count == 7 && invalid.All(s => s is "shape" or "malformed"),
            "local input rejects malformed and duplicate envelopes without logging the payload");
        got.Clear();
        invalid.Clear();
        reader.Push(new byte[Limit]);
        reader.Push("x"u8);
        reader.Push(Encoding.UTF8.GetBytes(second));
        reader.Push(bytes);
        check(Matches() && invalid.SequenceEqual(new[] { "oversize" }), "oversize input drops the entire line and resumes");
        invalid.Clear();
        got.Clear();
        reader.Push("{\"type\":\"old"u8);
        reader.Reset();
        reader.Push(bytes);
        check(Matches() && invalid.Count == 0, "reader discards incomplete messages on session change");
        var closed = false;
        var stop = new LocalJsonLines(_ => throw new IOException(), invalid.Add);
        try { stop.Push(bytes); }
        catch (IOException) { closed = true; }
        check(closed && invalid.Count == 0, "local input preserves handler shutdown");
    }
}
