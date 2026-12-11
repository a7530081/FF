using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Server;

internal sealed record SessionRecord(string OwnerId, string TokenHash);

internal sealed class SessionStore
{
    private readonly object gate = new();
    private readonly string path;
    private readonly Dictionary<string, SessionRecord> sessions;

    public SessionStore(string path)
    {
        this.path = path;
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        sessions = File.Exists(path) ? JsonSerializer.Deserialize<Dictionary<string, SessionRecord>>(File.ReadAllText(path))
            ?? throw new InvalidDataException("Session registry is empty.") : [];
    }

    public SessionReply Open(string? resumeToken)
    {
        lock (gate)
        {
            if (resumeToken is not null)
            {
                var owner = Authenticate(resumeToken) ?? throw new UnauthorizedAccessException("Unknown resume token.");
                return new SessionReply(owner, resumeToken);
            }
            var token = Convert.ToHexString(RandomNumberGenerator.GetBytes(32)).ToLowerInvariant();
            var ownerId = "owner-" + Guid.NewGuid().ToString("N");
            var record = new SessionRecord(ownerId, Hash(token));
            sessions.Add(record.TokenHash, record);
            var temporary = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try
            {
                File.WriteAllText(temporary, JsonSerializer.Serialize(sessions));
                File.Move(temporary, path, overwrite: true);
            }
            catch
            {
                sessions.Remove(record.TokenHash);
                throw;
            }
            finally { if (File.Exists(temporary)) File.Delete(temporary); }
            return new SessionReply(ownerId, token);
        }
    }

    public string? Authenticate(string token)
    {
        if (token.Length != 64) return null;
        lock (gate) return sessions.GetValueOrDefault(Hash(token))?.OwnerId;
    }

    private static string Hash(string token) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(token)));
}
