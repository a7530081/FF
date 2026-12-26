"""Decode selected native SCD MS-ADPCM sections through Lumina + Windows ACM.

Uses the installed Microsoft codec, not an approximated/reimplemented decoder.
Does not edit the shared audio bridge or original SqPack installation.
"""
from pathlib import Path
import array
import ctypes as C
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import wave

PROJECT = Path(__file__).resolve().parents[2]
WORKSPACE = PROJECT.parents[1]

PROGRAM = r'''using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;
using Lumina;
using Lumina.Data.Files;
using Lumina.Data.Parsing.Scd;
using var game = new GameData(args[1]);
var requests = JsonDocument.Parse(File.ReadAllText(args[0])).RootElement;
Directory.CreateDirectory(args[2]);
var reports = new List<object>();
foreach (var request in requests.EnumerateArray()) {
    var native = request.GetProperty("nativePath").GetString()!;
    var index = request.GetProperty("index").GetInt32();
    var resource = game.GetFile<ScdFile>(native) ?? throw new FileNotFoundException(native);
    if (resource.AudioDataCount != 1 || index != 0)
        throw new InvalidDataException("Only independently unambiguous one-audio-section SCD containers are mapped here; multi-section sound/track routing needs a dedicated resolver.");
    var sound = resource.GetAudio(index);
    if (sound.AudioBasicDesc.Format != AudioFormat.MsAdpcm || sound.AudioDataHeader is not AdpcmWaveFormat format)
        throw new InvalidDataException("Expected native MS-ADPCM section");
    var size = Marshal.SizeOf<AdpcmWaveFormat>();
    var pointer = Marshal.AllocHGlobal(size);
    byte[] header = new byte[size];
    try { Marshal.StructureToPtr(format, pointer, false); Marshal.Copy(pointer, header, 0, size); }
    finally { Marshal.FreeHGlobal(pointer); }
    var id = Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(native))).ToLowerInvariant()[..12] + "-" + index;
    var formatPath = Path.Combine(args[2], id + ".format");
    var audioPath = Path.Combine(args[2], id + ".adpcm");
    File.WriteAllBytes(formatPath, header); File.WriteAllBytes(audioPath, sound.AudioData);
    reports.Add(new { nativePath=native, index, formatPath, audioPath, descriptorSampleRate=sound.AudioBasicDesc.Rate, format.FormatTag, format.Channels,
        format.SamplesPerSec, format.BlockAlign, format.SamplesPerBlock, sourceSha256=Convert.ToHexString(SHA256.HashData(resource.Data)).ToLowerInvariant(),
        headerSha256=Convert.ToHexString(SHA256.HashData(header)).ToLowerInvariant(),
        compressedSha256=Convert.ToHexString(SHA256.HashData(sound.AudioData)).ToLowerInvariant() });
}
File.WriteAllText(Path.Combine(args[2], "lumina-selected-sections.json"), JsonSerializer.Serialize(reports,new JsonSerializerOptions{WriteIndented=true}));
'''


class WaveFormat(C.Structure):
    _pack_ = 2
    _fields_ = [("tag", C.c_ushort), ("channels", C.c_ushort), ("rate", C.c_uint32),
        ("average", C.c_uint32), ("alignment", C.c_ushort), ("bits", C.c_ushort), ("extra", C.c_ushort)]


class StreamHeader(C.Structure):
    _fields_ = [("size", C.c_uint32), ("status", C.c_uint32), ("user", C.c_size_t),
        ("source", C.c_void_p), ("sourceSize", C.c_uint32), ("sourceUsed", C.c_uint32), ("sourceUser", C.c_size_t),
        ("destination", C.c_void_p), ("destinationSize", C.c_uint32), ("destinationUsed", C.c_uint32),
        ("destinationUser", C.c_size_t), ("reserved", C.c_size_t * 10)]


def decode_acm(header_bytes, compressed):
    acm = C.WinDLL("msacm32.dll")
    acm.acmStreamOpen.argtypes = [C.POINTER(C.c_void_p), C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p, C.c_size_t, C.c_size_t, C.c_uint32]
    acm.acmStreamSize.argtypes = [C.c_void_p, C.c_uint32, C.POINTER(C.c_uint32), C.c_uint32]
    for name in ["acmStreamPrepareHeader", "acmStreamConvert", "acmStreamUnprepareHeader"]:
        getattr(acm, name).argtypes = [C.c_void_p, C.POINTER(StreamHeader), C.c_uint32]
    acm.acmStreamClose.argtypes = [C.c_void_p, C.c_uint32]
    def checked(name, *args):
        result = getattr(acm, name)(*args)
        if result:
            raise RuntimeError(f"Microsoft ACM {name} returned MMRESULT {result}")
    tag, channels, rate = struct.unpack_from("<HHI", header_bytes)
    if tag != 2 or channels not in [1, 2]:
        raise ValueError("Unexpected source MS-ADPCM format")
    source_format = C.create_string_buffer(header_bytes)
    target_format = WaveFormat(1, channels, rate, rate * channels * 2, channels * 2, 16, 0)
    stream = C.c_void_p()
    checked("acmStreamOpen", C.byref(stream), None, source_format, C.byref(target_format), None, 0, 0, 4)
    prepared = False
    try:
        size = C.c_uint32()
        checked("acmStreamSize", stream, len(compressed), C.byref(size), 0)
        source = C.create_string_buffer(compressed)
        destination = C.create_string_buffer(size.value)
        block = StreamHeader()
        block.size = C.sizeof(StreamHeader)
        block.source = C.cast(source, C.c_void_p)
        block.sourceSize = len(compressed)
        block.destination = C.cast(destination, C.c_void_p)
        block.destinationSize = size.value
        checked("acmStreamPrepareHeader", stream, C.byref(block), 0)
        prepared = True
        checked("acmStreamConvert", stream, C.byref(block), 0x10 | 0x20 | 4)
        if block.sourceUsed != len(compressed) or block.destinationUsed == 0:
            raise ValueError("ACM did not consume the complete source block stream")
        return destination.raw[:block.destinationUsed], channels, rate
    finally:
        if prepared:
            checked("acmStreamUnprepareHeader", stream, C.byref(block), 0)
        checked("acmStreamClose", stream, 0)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cache = PROJECT / "state/conversion-cache/enemies/animated-effects"
    tool = cache / "audio-tool"
    raw = cache / "audio-selected"
    tool.mkdir(exist_ok=True)
    raw.mkdir(exist_ok=True)
    manifest_path = cache / "enemy-effects.json"
    manifest = json.loads(manifest_path.read_text("utf-8"))
    requests = set()
    def collect(node):
        if isinstance(node, dict):
            if node.get("tag") == "C063":
                requests.add((node["path"], node["soundIndex"]))
            for child in node.values():
                collect(child)
        elif isinstance(node, list):
            for child in node:
                collect(child)
    collect(manifest["bindings"])
    request_path = tool / "requests.json"
    request_path.write_text(json.dumps([{"nativePath": path, "index": index} for path, index in sorted(requests)], indent=2), "utf-8")
    lumina = PROJECT / "tools/audio_bridge/bin/Release/net10.0"
    references = "".join(f'<Reference Include="{path.stem}"><HintPath>{path}</HintPath></Reference>' for path in lumina.glob('*.dll') if path.name not in ['AudioBridge.dll'])
    (tool / "EnemyAudio.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><AllowUnsafeBlocks>true</AllowUnsafeBlocks></PropertyGroup><ItemGroup>' + references + '</ItemGroup></Project>', "utf-8")
    (tool / "Program.cs").write_text(PROGRAM, "utf-8")
    dotnet = WORKSPACE / "work/engine_route/dotnet10/dotnet.exe"
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(WORKSPACE / 'work/engine_route/dotnet-home'),
        NUGET_PACKAGES=str(WORKSPACE / 'work/engine_route/nuget'), MSBuildEnableWorkloadResolver='false')
    result = subprocess.run([str(dotnet), 'build', str(tool / 'EnemyAudio.csproj'), '-c', 'Release', '--ignore-failed-sources', '-p:NuGetAudit=false', '-m:1', '-v:q'],
        capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=subprocess.CREATE_NO_WINDOW, env=env, timeout=120)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    result = subprocess.run([str(dotnet), str(tool / 'bin/Release/net10.0/EnemyAudio.dll'), str(request_path),
        r'D:\Download\FINAL FANTASY XIV TC\game\sqpack', str(raw)], capture_output=True, text=True, encoding='utf-8', errors='replace',
        creationflags=subprocess.CREATE_NO_WINDOW, env=env, timeout=90)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    sections = json.loads((raw / 'lumina-selected-sections.json').read_text())
    decoded = {}
    for section in sections:
        compressed = Path(section['audioPath']).read_bytes()
        header = Path(section['formatPath']).read_bytes()
        if section['sourceSha256'] != manifest['soundReports'][section['nativePath']]['sourceSha256']:
            raise ValueError('SCD source hash mismatch')
        pcm, channels, rate = decode_acm(header, compressed)
        output = Path(section['audioPath']).with_suffix('.wav')
        with wave.open(str(output), 'wb') as stream:
            stream.setnchannels(channels); stream.setsampwidth(2); stream.setframerate(rate); stream.writeframes(pcm)
        samples = array.array('h', pcm)
        peak = max(abs(sample) for sample in samples)
        rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples))
        if peak == 0 or len(pcm) % (2 * channels):
            raise ValueError('Decoded audio is empty/silent/misaligned')
        row = {**section, 'output': str(output), 'status': 'native-msadpcm-to-pcm16', 'decoder': 'Installed Microsoft Windows ACM MS-ADPCM codec',
            'decodedSha256': hashlib.sha256(output.read_bytes()).hexdigest(), 'decodedSampleFrames': len(pcm) // (2 * channels),
            'durationSeconds': len(pcm) / (2 * channels * rate), 'peakPcm16': peak, 'rmsPcm16': rms}
        decoded[(section['nativePath'], section['index'])] = row
        print(section['nativePath'], section['index'], row['durationSeconds'], flush=True)
    def update(node):
        if isinstance(node, dict):
            if node.get('tag') == 'C063':
                node['decodedAudio'] = decoded.get((node['path'], node['soundIndex']))
            for child in list(node.values()):
                update(child)
        elif isinstance(node, list):
            for child in node:
                update(child)
    update(manifest['bindings'])
    manifest['decodedAudio'] = list(decoded.values())
    manifest['unresolvedAudioRouting'] = [{'nativePath': row['nativePath'], 'nativeSoundEntryIndex': row['soundIndex'],
        'audioDataCount': manifest['soundReports'][row['nativePath']].get('audioSections'),
        'reason': 'AVFX sound index is a sound-entry reference, not assumed to index the audio-section array. Sound/track/audio route and emitter scheduling remain unresolved.'}
        for row in manifest.get('avfxSoundBindings', [])]
    manifest['audioDecoderReferences'] = ['https://github.com/NotAdam/Lumina/blob/master/src/Lumina/Data/Files/ScdFile.cs',
        'https://learn.microsoft.com/en-us/windows/win32/api/msacm/nf-msacm-acmstreamopen',
        'https://learn.microsoft.com/en-us/windows/win32/api/msacm/ns-msacm-acmstreamheader']
    manifest_path.write_text(json.dumps(manifest, indent=2), 'utf-8')
    report = {'sections': list(decoded.values()), 'count': len(decoded),
        'scope': 'Real native SCD MS-ADPCM sections decoded by Microsoft ACM to non-silent PCM16. Engine playback, attenuation/mixing and native event synchronization need separate checks.'}
    (PROJECT / 'evidence/enemy-motion/audio-decoding.json').write_text(json.dumps(report, indent=2), 'utf-8')
    summary_path = PROJECT / 'evidence/enemy-motion/effects-audit.json'
    summary = json.loads(summary_path.read_text('utf-8'))
    summary['audioSectionsDecodedByOriginalOggOnlyBridge'] = summary.get('audioSectionsDecoded', 0)
    summary['audioSectionsDecoded'] = len(decoded)
    summary['unresolvedAudioRouting'] = manifest['unresolvedAudioRouting']
    summary['independentPapClockProofCount'] = len(manifest.get('presentationClock', {}).get('independentPapProof', []))
    summary_path.write_text(json.dumps(summary, indent=2), 'utf-8')


if __name__ == '__main__':
    main()
