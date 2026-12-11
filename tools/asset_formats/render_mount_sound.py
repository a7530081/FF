"""Render the TC mounts' normal SCD sound descriptors, tracks and MS-ADPCM sections."""
import hashlib
import struct
import sys
import wave

import numpy as np
from decode_enemy_audio import decode_acm

COMMANDS = {
    0: ("End", ""), 1: ("Volume", "fI"), 2: ("Pitch", "fI"), 3: ("Interval", "I"),
    5: ("ReleaseRate", "I"), 6: ("Panning", "fI"), 7: ("KeyOn", ""), 9: ("RandomPitch", "ff"),
    12: ("KeyOff", ""), 29: ("ModulationOff", "I"), 33: ("FrPanning", "fI"),
    47: ("Version","H"), 63: ("ChannelVolumeZeroOne","bbhh"),
}


def read_scd(install, native):
    import zlib
    sys.path.insert(0,str(install/"素材提取"))
    from export_sqpack import entries, extract
    bank=install/"game/sqpack/ffxiv"
    packed=dict(entries(bank/"070000.win32.index2"))[zlib.crc32(native.lower().encode("ascii")) ^ 0xffffffff]
    with (bank/f"070000.win32.dat{(packed & 14) >> 1}").open("rb") as source:
        return extract(source,(packed & ~15)*8)[0]


def track_commands(data, offset):
    elapsed=0
    records=[]
    while offset+2<=len(data):
        code,=struct.unpack_from("<H",data,offset)
        name,fmt=COMMANDS[code]
        args=struct.unpack_from("<"+fmt,data,offset+2)
        records.append({"offset":offset,"op":name,"arguments":args,"timeMs":elapsed})
        if name=="End": return records
        if name=="Interval": elapsed+=args[0]
        if name=="ChannelVolumeZeroOne" and args!=(0,0,6,0):
            raise ValueError("This call uses an unsupported channel volume envelope")
        offset+=2+struct.calcsize("<"+fmt)
    raise ValueError("Missing end-of-track")


def resample(pcm, source_rate, output_rate):
    # A 64-tap windowed sinc interpolates the two slightly different original sample rates.
    size=round(len(pcm)*output_rate/source_rate)
    result=np.zeros(size)
    taps=np.arange(-31,33)
    padded=np.pad(pcm,(32,33))
    cutoff=min(1,output_rate/source_rate)
    for start in range(0,size,2048):
        times=np.arange(start,min(start+2048,size))*source_rate/output_rate
        base=np.floor(times).astype(int)
        offsets=times[:,None]-(base[:,None]+taps)
        weights=cutoff*np.sinc(cutoff*offsets)*np.sinc(offsets/32)
        weights/=weights.sum(axis=1,keepdims=True)
        result[start:start+len(times)]=(padded[base[:,None]+taps+32]*weights).sum(axis=1)
    return result


def render(install, output, native, index=None):
    """index selects one entry of a multi-sound bank (AVFX emitter SdNo); None keeps the single-sound contract."""
    data=read_scd(install,native)
    if data[:8]!=b"SEDBSSCF" or struct.unpack_from("<I",data,8)[0]!=3: raise ValueError("Unsupported SCD header")
    header,=struct.unpack_from("<H",data,14)
    sounds,tracks,sections=struct.unpack_from("<HHH",data,header)
    track_table,audio_table=struct.unpack_from("<II",data,header+8)
    if index is not None and not 0 <= index < sounds: raise ValueError(f"{native}: sound {index} outside its table of {sounds}")
    sound_at,=struct.unpack_from("<I",data,header+32+4*(index or 0))
    count,bus,priority,mode,flags,master=struct.unpack_from("<BBBBIf",data,sound_at)
    if (sounds != 1 and index is None) or mode != 1 or (flags != 0x2000 and not (index is not None and flags == 0x12000)) or not (0 < count <= tracks):
        raise ValueError(f"{native}: expected a single normal sound with its own track list and play length")
    extra=sound_at+16
    extra_len,length_ms=struct.unpack_from("<HI",data,extra+2)
    pairs=[struct.unpack_from("<HH",data,extra+extra_len+4*i) for i in range(count)]
    if any(track >= tracks or audio >= sections for track, audio in pairs):
        raise ValueError(f"{native}: track or sample index outside its table")
    rate=44100
    mixed=None
    rows=[]
    for track,audio in pairs:
        offset,=struct.unpack_from("<I",data,track_table+track*4)
        items=track_commands(data,offset)
        commands={item["op"]:item for item in items}
        for op in ("KeyOn", "KeyOff", "Volume", "Pitch", "Panning"):
            if sum(item["op"] == op for item in items) != 1:
                raise ValueError(f"{native}: track {track} requires exactly one {op}")
        on=commands["KeyOn"]["timeMs"]
        off=commands["KeyOff"]["timeMs"]
        track_gain, ramp=commands["Volume"]["arguments"]
        gain=track_gain*master
        if not (0 <= on < off <= length_ms) or ramp or commands["Volume"]["timeMs"] > on:
            raise ValueError(f"{native}: unsupported length or volume change")
        if commands["Pitch"]["arguments"] != (1.0, 0) or commands["Panning"]["arguments"] != (0.0, 0):
            raise ValueError(f"{native}: unexpected pitch or stereo pan")
        random_range = commands.get("RandomPitch",{}).get("arguments")
        if random_range and not (random_range[1] <= 1.0 <= random_range[0]):
            raise ValueError(f"{native}: neutral pitch lies outside the source random range")
        sound,=struct.unpack_from("<I",data,audio_table+4*audio)
        size,channels,sample_rate,codec,loop_start,loop_end,sub_size,section_flags=struct.unpack_from("<8I",data,sound)
        if channels not in (1,2) or (codec,loop_start,loop_end)!=(12,0,0):
            raise ValueError(f"{native}: expected nonlooping mono or stereo MS-ADPCM")
        if mixed is None:
            mixed=np.zeros((round(length_ms*rate/1000),channels))
        if mixed.shape[1] != channels:
            raise ValueError(f"{native}: mixed channel configurations require an explicit stream layout")
        first=sound+32+sub_size
        wave_format=sound+32
        if section_flags & 1:
            marker_size,=struct.unpack_from("<I",data,wave_format+4)
            if not (20 <= marker_size <= sub_size-18):
                raise ValueError(f"{native}: invalid marker chunk size")
            wave_format+=marker_size
        compressed=data[first:first+size]
        pcm,c,r=decode_acm(data[wave_format:first],compressed)
        if r!=sample_rate or c!=channels or len(compressed)!=size: raise ValueError("Codec metadata mismatch")
        native_pcm=np.frombuffer(pcm,dtype="<i2").reshape(-1,channels)
        samples=np.column_stack([resample(channel,sample_rate,rate) for channel in native_pcm.T])
        a,b=round(on*rate/1000),min(round(off*rate/1000),len(mixed))
        used=min(len(samples),b-a)
        mixed[a:a+used]+=samples[:used]*gain
        rows.append({"track":track,"audioSection":audio,"keyOnMs":on,"keyOffMs":off,
            "rate":sample_rate,"channels":channels,"frames":len(native_pcm),"trackVolume":track_gain,"gain":gain,"commands":items,
            "adpcmSha256":hashlib.sha256(compressed).hexdigest(),"pcm16Sha256":hashlib.sha256(pcm).hexdigest(),
            "outputStartFrame":a,"mixedFrames":used,"sectionFlags":section_flags})
    peak=float(np.max(np.abs(mixed)))
    if peak<=1 or peak>32767: raise ValueError(f"Unexpected rendered PCM peak {peak}")
    out=np.rint(mixed).astype("<i2")
    with wave.open(str(output),"wb") as file:
        file.setparams((out.shape[1],2,rate,0,"NONE","")); file.writeframes(out.tobytes())
    with wave.open(str(output),"rb") as file:
        if file.getnframes()!=len(out) or file.readframes(len(out))!=out.tobytes(): raise ValueError("WAV round trip failed")
    sha=hashlib.sha256(data).hexdigest()
    proof={"nativePath":native,"sourceSha256":sha,"soundType":"Normal",
        "trackAudioPairs":pairs,"bus":bus,"priority":priority,"masterVolume":master,"playTimeMs":length_ms,"tracks":rows,
        "render":{"channels":out.shape[1],"rate":rate,"frames":len(out),"peak":peak,"rms":float(np.sqrt(np.mean(mixed*mixed))),
                  "file":output.name,"sha256":hashlib.sha256(output.read_bytes()).hexdigest(),
                  "pitchChoice":"The WAV uses neutral pitch where the source allows random variation. Ranges are recorded on the original track commands."},
        "formatReferences":["https://github.com/NotAdam/Lumina/blob/master/src/Lumina/Data/Files/ScdFile.cs",
                            "https://github.com/0ceal0t/Dalamud-VFXEditor/tree/49012104303caae373ac4b37b385a3affedca472/VFXEditor/Formats/ScdFormat"]}
    return proof
