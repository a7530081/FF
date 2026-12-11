using System.Numerics;
using System.Text;

namespace Reimagined.Geometry;

public enum CollisionSourceKind : byte
{
    Tile = 0,
    MeshInstance = 1,
    AnalyticBgPart = 2,
    CollisionBoxShape = 3,
    CollisionBoxMesh = 4,
}

public readonly record struct CollisionSource(CollisionSourceKind Kind, string Label);

/// <summary>
/// World-space collision triangles baked from the installed PCB files ("RCOL" v1, written by
/// tools/territory/bake_collision.py; layout in docs/territory-pipeline.md, section Collision).
/// </summary>
public sealed class CollisionPack
{
    public const uint Version = 1;
    /// <summary>9 floats per triangle: x0,y0,z0,x1,y1,z1,x2,y2,z2 (FFXIV world space, Y up).</summary>
    public float[] Vertices { get; }
    public ulong[] Materials { get; }
    public uint[] SourceIndex { get; }
    public CollisionSource[] Sources { get; }
    public Vector3 BoundsMin { get; }
    public Vector3 BoundsMax { get; }
    public int TriangleCount => Materials.Length;

    public CollisionPack(float[] vertices, ulong[] materials, uint[] sourceIndex, CollisionSource[] sources)
    {
        if (vertices.Length != materials.Length * 9 || sourceIndex.Length != materials.Length)
            throw new ArgumentException("Triangle arrays disagree in length.");
        Vertices = vertices; Materials = materials; SourceIndex = sourceIndex; Sources = sources;
        var min = new Vector3(float.MaxValue); var max = new Vector3(float.MinValue);
        for (var i = 0; i < vertices.Length; i += 3)
        {
            var v = new Vector3(vertices[i], vertices[i + 1], vertices[i + 2]);
            min = Vector3.Min(min, v); max = Vector3.Max(max, v);
        }
        BoundsMin = vertices.Length == 0 ? Vector3.Zero : min;
        BoundsMax = vertices.Length == 0 ? Vector3.Zero : max;
    }

    public static CollisionPack Load(string path)
    {
        using var stream = File.OpenRead(path);
        return Read(stream);
    }

    public static CollisionPack Read(Stream stream)
    {
        using var reader = new BinaryReader(stream, Encoding.UTF8, leaveOpen: true);
        if (Encoding.ASCII.GetString(reader.ReadBytes(4)) != "RCOL") throw new InvalidDataException("Not an RCOL collision pack.");
        var version = reader.ReadUInt32();
        if (version != Version) throw new InvalidDataException($"Unsupported RCOL version {version}.");
        var triangles = checked((int)reader.ReadUInt32());
        var sourceCount = checked((int)reader.ReadUInt32());
        reader.ReadBytes(24 + 8); // stored bounds (recomputed) + reserved
        var vertices = new float[triangles * 9];
        for (var i = 0; i < vertices.Length; i++) vertices[i] = reader.ReadSingle();
        var materials = new ulong[triangles];
        for (var i = 0; i < triangles; i++) materials[i] = reader.ReadUInt64();
        var sourceIndex = new uint[triangles];
        for (var i = 0; i < triangles; i++)
        {
            sourceIndex[i] = reader.ReadUInt32();
            if (sourceIndex[i] >= sourceCount) throw new InvalidDataException("Source index out of range.");
        }
        var sources = new CollisionSource[sourceCount];
        for (var i = 0; i < sourceCount; i++)
        {
            var kind = (CollisionSourceKind)reader.ReadByte();
            reader.ReadByte();
            var length = reader.ReadUInt16();
            sources[i] = new CollisionSource(kind, Encoding.UTF8.GetString(reader.ReadBytes(length)));
        }
        if (stream.CanSeek && stream.Position != stream.Length) throw new InvalidDataException("Trailing bytes in RCOL pack.");
        return new CollisionPack(vertices, materials, sourceIndex, sources);
    }
}
