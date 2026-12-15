using Reimagined.Runs;

namespace Reimagined.OriginalFront;

// SaveStore persists replay keys across restarts. A bridge can start at the
// same tick and issue the same sequence again, so give each its own namespace.
internal sealed class BridgeOperations
{
    private readonly string session = Guid.NewGuid().ToString("N");
    private long sequence;

    public Operation Next(string kind,string owner,string character)
    {
        // Leave room under the 128-character store limit for derived operations.
        var label = kind.Length > 40 ? kind[..40] : kind;
        return new($"of-{label}-{session}-{Interlocked.Increment(ref sequence)}",owner,character);
    }
}
