using System.Text.Json;
namespace Reimagined.Runs;

public sealed class QuestWorkSnapshot
{
    private readonly byte[] packed;
    public int QuestId { get; }
    public int Sequence { get; }
    public ReadOnlySpan<byte> Packed => packed;

    private QuestWorkSnapshot(int questId, int sequence, byte[] bytes)
    {
        QuestId=questId;
        Sequence=sequence;
        packed=bytes;
    }

    // The host takes the snapshot while it owns this character's state/read transaction.
    public static QuestWorkSnapshot? FromActive(ClientQuestLog log,int questId) =>
        log.Active.TryGetValue(questId,out var progress) ? Capture(questId,progress) : null;

    public static QuestWorkSnapshot? Capture(int questId,QuestProgress progress)
    {
        if(questId<=0 || progress.Seq is <0 or >255 || progress.Counters is null) return null;
        int[] bytes;
        try { bytes=progress.VarBytes(); }
        catch(InvalidDataException) { return null; }
        if(bytes.Length!=6 || bytes.Any(v=>v is <0 or >255)) return null;
        return new QuestWorkSnapshot(questId,progress.Seq,Array.ConvertAll(bytes,v=>(byte)v));
    }

    internal static bool IsShortField(ReadOnlySpan<char> name) =>
        name.Length==2 && name[0] is >= 'A' and <= 'F' && name[1] is 'L' or 'H';

    public bool TryRead(string field,out int value)
    {
        value=0;
        if(field is null) return false;
        var name=field.AsSpan();
        if(name.StartsWith("UI8",StringComparison.Ordinal)) name=name[3..];
        if(!IsShortField(name)) return false;
        var b=packed[name[0]-'A'];
        value=name[1]=='L' ? b&15 : b>>4;
        return true;
    }
}

public sealed class QuestObjectiveDisplay
{
    private sealed record Arm(string? Field,int Minimum);
    private readonly Dictionary<(int,int),Arm> checks=[];

    public QuestObjectiveDisplay(string file)
    {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(file));
        foreach(var quest in doc.RootElement.EnumerateObject())
        {
            if(!int.TryParse(quest.Name,out var id) || id<=0) throw new InvalidDataException("invalid quest key");
            foreach(var entry in quest.Value.EnumerateObject())
            {
                if(!int.TryParse(entry.Name,out var index) || index<0) throw new InvalidDataException("invalid objective key");
                var row=entry.Value;
                if(row.ValueKind==JsonValueKind.False) { checks.Add((id,index),new Arm(null,0)); continue; }
                if(row.ValueKind!=JsonValueKind.Array || row.GetArrayLength()!=2 ||
                    row[0].ValueKind!=JsonValueKind.String || !QuestWorkSnapshot.IsShortField(row[0].GetString().AsSpan()) ||
                    !row[1].TryGetInt32(out var minimum) || minimum<0)
                    throw new InvalidDataException("unsupported native predicate");
                checks.Add((id,index),new Arm(row[0].GetString(),minimum));
            }
        }
    }

    public bool? Checked(QuestWorkSnapshot? snapshot,int objective,int? seqZero=null,bool enabled=false)
    {
        if(!enabled || snapshot is null || seqZero is <0 or >255 ||
            !checks.TryGetValue((snapshot.QuestId,objective),out var arm)) return null;
        if(seqZero==snapshot.Sequence || arm.Field is null) return false;
        if(!snapshot.TryRead(arm.Field,out var count)) return null;
        bool withoutGuard=count>=arm.Minimum;
        // If SEQ_0 is unknown, the guarded branch is false. Emit only a value shared by both paths.
        return seqZero.HasValue || !withoutGuard ? withoutGuard : null;
    }
}
