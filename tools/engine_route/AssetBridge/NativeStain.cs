using System.Buffers.Binary;
using System.Security.Cryptography;
using Lumina;
using Lumina.Data;
using xivModdingFramework.Materials.DataContainers;
using xivModdingFramework.Materials.FileTypes;

internal sealed class NativeStain
{
    // These TC characterlegacy.shpk materials use a 32-row 7.x colorset but
    // refer to the original (100..612) keys in stainingtemplate.stm.
    private const STM.EStainingTemplate Format = STM.EStainingTemplate.Endwalker;
    private readonly byte[] table;
    private readonly Dictionary<ushort, int> offsets = new();
    private readonly Dictionary<ushort, StainingTemplateEntry> entries = new();
    private readonly byte[] stains;
    private readonly string hash;
    private readonly bool shortOffsets;

    public NativeStain(GameData game, byte primary, byte secondary)
    {
        stains = [primary, secondary];
        var path = STM.STMFilePaths[Format];
        table = (game.GetFile<FileResource>(path) ?? throw new FileNotFoundException(path)).Data;
        var version = BinaryPrimitives.ReadUInt16LittleEndian(table.AsSpan(2));
        if (version != 0x101)
            throw new InvalidDataException($"Unsupported native stain table {version:X4}");
        shortOffsets = BinaryPrimitives.ReadUInt16LittleEndian(table.AsSpan(10)) != 0;
        var count = BinaryPrimitives.ReadUInt16LittleEndian(table.AsSpan(4));
        var stride = shortOffsets ? 2 : 4;
        int ReadIndex(int index) => shortOffsets ? BinaryPrimitives.ReadUInt16LittleEndian(table.AsSpan(8 + index * stride))
            : checked((int)BinaryPrimitives.ReadUInt32LittleEndian(table.AsSpan(8 + index * stride)));
        for (int i = 0; i < count; i++)
            offsets.Add(checked((ushort)ReadIndex(i)), checked(8 + count * stride * 2 + ReadIndex(count + i) * 2));
        hash = Convert.ToHexString(SHA256.HashData(table)).ToLowerInvariant();
    }

    public object? Apply(XivMtrl material)
    {
        if (material.ColorSetDyeData.Length == 0 || material.ShaderPackRaw != "characterlegacy.shpk") return null;
        if (material.ColorSetDyeData.Length != 128 || material.ColorSetData.Count != 1024)
            throw new InvalidDataException($"Unexpected dyed colorset layout: {material.MTRLPath}");
        var rows = new List<object>();
        for (int row = 0; row < 32; row++)
        {
            var rule = BinaryPrimitives.ReadUInt32LittleEndian(material.ColorSetDyeData.AsSpan(row * 4));
            var channel = (int)((rule >> 27) & 3);
            var flags = (int)(rule & 0xfff);
            var template = STM.GetTemplateKeyFromMaterialData(rule);
            if (flags == 0 || channel >= stains.Length || stains[channel] == 0 || template == 0) continue;
            if (!offsets.TryGetValue(template, out var offset))
                throw new InvalidDataException($"Native stain template {template} missing");
            if (!entries.TryGetValue(template, out var dye))
                entries[template] = dye = new StainingTemplateEntry(table, offset, Format, shortOffsets);
            var writes = 0;
            foreach (var (field, target) in StainingTemplateEntry.TemplateEntryOffsetToColorsetOffset[Format])
            {
                if ((flags & (1 << field)) == 0) continue;
                var values = dye.GetData(field, stains[channel] - 1);
                if (values == null) continue;
                for (var i = 0; i < values.Length; i++)
                    material.ColorSetData[row * 32 + target + i] = values[i];
                writes += values.Length;
            }
            var rgb = material.ColorSetData.Skip(row * 32).Take(3).Select(value => (float)value).ToArray();
            rows.Add(new { row, channel, stain = stains[channel], template, flags, writes, diffuseLinear = rgb });
        }
        return new { source = STM.STMFilePaths[Format], sha256 = hash, stains = stains.Select(id => (int)id), rows };
    }
}
