"""Bounds-checked AMB/ENVB metadata inspection using published Physis layouts.

References: github.com/redstrate/Physis/src/{amb.rs,envb.rs,envs/}.
This independently written reader retains source values, not a lighting emulator.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def inspect(path):
    data = path.read_bytes()
    def read(fmt, offset):
        if offset < 0 or offset + struct.calcsize('<' + fmt) > len(data):
            raise ValueError('Native field outside declared file')
        return struct.unpack_from('<' + fmt, data, offset)
    def color(offset):
        r, g, b, a, intensity = read('4Bf', offset)
        return {'rgba': [r, g, b, a], 'intensity': intensity}
    report = {'file': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    if data[:4] == b'AMB\0':
        version, endian, subtype = read('HBB', 4)
        if (version, endian, subtype) != (1, 0, 0):
            raise ValueError('Unsupported AMB variant')
        counts = read('32i', 44)
        if any(n < 0 for n in counts) or 172 + sum(counts)*112 != len(data):
            raise ValueError('AMB keyframe table does not match payload')
        frames = []
        offset = 172
        for slot, count in enumerate(counts):
            for _ in range(count):
                values = read('28f', offset)
                frames.append({'weather_slot': slot, 'time_seconds': values[-1],
                               'red': values[:9], 'green': values[9:18], 'blue': values[18:27]})
                offset += 112
        report.update(format='AMB', sky_visibility_sh=read('9f',8), frames=frames)
    elif data[:4] == b'ENVB':
        length, count = read('II',4)
        if length != len(data) or count != 1 or data[12:16] != b'ENVS':
            raise ValueError('Unsupported ENVB container')
        size, version, offset, section_count, auxiliary = read('IIiIi',16)
        if version != 6 or size != 24:
            raise ValueError('Unsupported ENVS layout')
        sections = []
        for i in range(section_count):
            section = 20 + offset + i*16
            relative, timeline_count, owner, footer = read('4I',section)
            timelines = []
            for j in range(timeline_count):
                timeline = section + relative + j*12
                frame_table, frame_count, kind = read('iII',timeline)
                offsets = read('i'*frame_count,timeline+frame_table)
                frames = []
                for value in offsets:
                    at = timeline + frame_table + value
                    frame = {'offset':at,'time_seconds':read('f',at)[0]}
                    if kind == 0:
                        v=read('fi3fiif3f',at)
                        frame.update(ambient_light_scale=v[2],ambient_light_saturation=v[3],ambient_attenuation=v[4],
                                     extra_ambient_weight=v[7],extra_parameter=v[8],parameters=v[9:],
                                     sunlight=color(at+v[1]),extra_ambient=color(at+v[5]),moonlight=color(at+v[6]))
                    elif kind == 6:
                        v = read('4f', at)
                        frame.update(layer0_azimuth=v[1], unknown=v[2], layer0_max_strength=v[3])
                        if read('4s', at + 16)[0] == b'007V':
                            frame.update(zip(('layer1_azimuth', 'layer0_wavelength', 'layer1_max_strength',
                                              'layer1_wavelength', 'layer0_min_strength', 'layer1_min_strength'),
                                             read('6f', at + 20)))
                    elif kind == 9:
                        v=read('7f',at)
                        frame.update(zip(['time_seconds','adaptation_rate','adapted_luminance_w','adapted_luminance_x',
                                          'adapted_luminance_y','tonemap_y','tonemap_x'],v))
                    elif kind == 10:
                        v=read('5fif5f',at)
                        frame.update(hue=v[1],saturation=v[2],brightness=v[3],contrast=v[4],
                                     filter_color=color(at+v[5]),filter_intensity=v[6],sepia=v[7],grayscale=v[8],
                                     negative=v[9],lut_black=v[10],lut_white=v[11])
                    elif kind == 13:
                        v=read('fi6f',at)
                        frame.update(fog_color=color(at+v[1]),start_distance=v[2],intensity0=v[3],fade_distance=v[4],
                                     intensity1=v[5],parameter=v[6],blend=v[7])
                        if read('4s', at + 32)[0] == b'007V':
                            fields = ('density_percent', 'exponential_height', 'height_falloff',
                                      'start_distance', 'minimum_opacity', 'second_density_percent',
                                      'second_height_delta', 'second_height_falloff',
                                      'directional_inscattering_start', 'directional_inscattering_intensity',
                                      'directional_inscattering_exponent')
                            extended = dict(zip(fields, read('11f', at + 36)))
                            extended['directional_inscattering_color'] = color(at + read('i', at + 80)[0])
                            extended['use_height_fog_update'] = bool(read('B', at + 84)[0])
                            frame['dawntrail'] = extended
                    else:
                        frame['scope']='Other native timeline kind retained by offset; not decoded here'
                    frames.append(frame)
                timelines.append({'kind':kind,'frames':frames})
            sections.append({'owner_id':owner,'cycle_seconds':read('f',section+footer)[0], 'timelines':timelines})
        report.update(format='ENVB',version=version,sections=sections)
    else:
        raise ValueError('Unsupported environment signature')
    report['scope']='Source metadata only. Native weather-slot selection, SH convolution, local light attenuation and post-process equations need runtime parity validation.'
    return report


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(inspect(args.input),indent=2),encoding='utf-8')
    print(str(args.output))
