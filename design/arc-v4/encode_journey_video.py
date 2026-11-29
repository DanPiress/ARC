"""Encode the lossless journey masters into one H.264 video per journey set, plus its frame index.

  blender --background --factory-startup --python design/arc-v4/encode_journey_video.py -- <dst_root> <masters_root> [sets] [crf]

Sets: desktop (1920x1200), desktop-s (1440x900, from the desktop masters), phone (828x1794).
Writes <dst_root>/<set>.mp4 and <dst_root>/<set>.json, read by src/journeyVideo.ts (WebCodecs) beside the WEBP
frames of encode_journey.py, which stay as the fallback.

Encoding: H.264 High, no B-frames (decode order is display order), a key frame every 8 frames (any frame is at
most 8 decodes away), quality preset HIGH (visually lossless at these sizes), 4:2:0.
The index lists each frame's byte range in the MP4 so the page needs no demuxer.
"""
import base64
import json
import pathlib
import struct
import sys

import bpy

args = sys.argv[sys.argv.index('--') + 1:]
dst_root = pathlib.Path(args[0]).resolve()
SRC = pathlib.Path(args[1]).resolve()
SETS = {'desktop': ('desktop', 1920, 1200), 'desktop-s': ('desktop', 1440, 900), 'phone': ('phone', 828, 1794)}
chosen = args[2].split(',') if len(args) > 2 and args[2] else list(SETS)
crf = args[3] if len(args) > 3 else 'HIGH'
GOP = 8


def boxes(buf, start, end):
    i = start
    while i < end:
        size, typ = struct.unpack('>I4s', buf[i:i + 8])
        hdr = 8
        if size == 1:
            size = struct.unpack('>Q', buf[i + 8:i + 16])[0]
            hdr = 16
        elif size == 0:
            size = end - i
        yield typ.decode('latin1'), i + hdr, i + size
        i += size


def find(buf, s, e, path):
    for t, a, b in boxes(buf, s, e):
        if t == path[0]:
            return (a, b) if len(path) == 1 else find(buf, a, b, path[1:])
    return None


def index_mp4(path):
    data = path.read_bytes()
    moov = find(data, 0, len(data), ['moov'])
    for t, a, b in boxes(data, *moov):
        if t != 'trak':
            continue
        hd = find(data, a, b, ['mdia', 'hdlr'])
        if data[hd[0] + 8:hd[0] + 12] != b'vide':
            continue
        stbl = find(data, a, b, ['mdia', 'minf', 'stbl'])
        assert not find(data, *stbl, ['ctts']), 'B-frames present: decode order would differ from display order'
        stsd = find(data, *stbl, ['stsd'])
        ent = next(boxes(data, stsd[0] + 8, stsd[1]))
        assert ent[0] == 'avc1', ent[0]
        w, h = struct.unpack('>HH', data[ent[1] + 24:ent[1] + 28])
        avcc = find(data, ent[1] + 78, ent[2], ['avcC'])
        desc = data[avcc[0]:avcc[1]]
        sz = find(data, *stbl, ['stsz'])
        fixed, n = struct.unpack('>II', data[sz[0] + 4:sz[0] + 12])
        sizes = [fixed] * n if fixed else list(struct.unpack('>%dI' % n, data[sz[0] + 12:sz[0] + 12 + 4 * n]))
        co = find(data, *stbl, ['stco'])
        big = co is None
        if big:
            co = find(data, *stbl, ['co64'])
        nc = struct.unpack('>I', data[co[0] + 4:co[0] + 8])[0]
        chunks = struct.unpack('>%d%s' % (nc, 'Q' if big else 'I'), data[co[0] + 8:co[0] + 8 + (8 if big else 4) * nc])
        sc = find(data, *stbl, ['stsc'])
        ns = struct.unpack('>I', data[sc[0] + 4:sc[0] + 8])[0]
        runs = [struct.unpack('>III', data[sc[0] + 8 + 12 * i:sc[0] + 20 + 12 * i]) for i in range(ns)]
        ss = find(data, *stbl, ['stss'])
        if ss:
            nk = struct.unpack('>I', data[ss[0] + 4:ss[0] + 8])[0]
            keys = set(struct.unpack('>%dI' % nk, data[ss[0] + 8:ss[0] + 8 + 4 * nk]))
        else:
            keys = set(range(1, n + 1))
        samples = []
        si = 0
        for ci, off in enumerate(chunks):
            per = next(r[1] for r in reversed(runs) if r[0] <= ci + 1)
            for _ in range(per):
                samples.append([off, sizes[si], 1 if si + 1 in keys else 0])
                off += sizes[si]
                si += 1
        offsets = [s[0] for s in samples]
        assert offsets == sorted(offsets), 'frames are not stored in order'
        return {
            'codec': 'avc1.%02x%02x%02x' % (desc[1], desc[2], desc[3]),
            'width': w,
            'height': h,
            'description': base64.b64encode(desc).decode(),
            'samples': samples,
        }
    raise SystemExit('no video track')


scene = bpy.context.scene
r = scene.render
r.resolution_percentage = 100
r.fps = 30
r.use_sequencer = True
r.use_compositing = False
scene.view_settings.view_transform = 'Standard'  # the masters are already display-referred
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
scene.display_settings.display_device = 'sRGB'
s = r.image_settings
try:
    s.media_type = 'VIDEO'
except (AttributeError, TypeError):
    pass
s.file_format = 'FFMPEG'
f = r.ffmpeg
f.format = 'MPEG4'
f.codec = 'H264'
f.constant_rate_factor = crf
f.ffmpeg_preset = 'BEST'
f.gopsize = GOP
f.use_max_b_frames = True
f.max_b_frames = 0
f.audio_codec = 'NONE'

dst_root.mkdir(parents=True, exist_ok=True)
scene.sequence_editor_create()
strips = scene.sequence_editor.strips
for name in chosen:
    src_dev, width, height = SETS[name]
    masters = {}
    for p in sorted((SRC / src_dev).glob('*.webp')) + sorted((SRC / src_dev).glob('*.png')):
        masters[p.stem] = p  # a PNG master wins over an earlier WEBP one
    files = [masters[k] for k in sorted(masters)]
    for st in list(strips):
        strips.remove(st)
    st = strips.new_image(name, str(files[0]), 1, 1)
    for p in files[1:]:
        assert p.parent == files[0].parent
        st.elements.append(p.name)
    st.frame_final_duration = len(files)
    r.resolution_x = width
    r.resolution_y = height
    scene.frame_start = 1
    scene.frame_end = len(files)
    out = dst_root / f'{name}.mp4'
    r.filepath = str(out)
    bpy.ops.render.render(animation=True)
    idx = index_mp4(out)
    assert (idx['width'], idx['height']) == (width, height), (idx['width'], idx['height'])
    assert len(idx['samples']) == len(files), (len(idx['samples']), len(files))
    (dst_root / f'{name}.json').write_text(json.dumps(idx, separators=(',', ':')))
    print(f'ENCODED VIDEO {name}: {len(files)} frames, {out.stat().st_size / 1e6:.2f} MB, {idx["codec"]}, '
          f'{sum(s[2] for s in idx["samples"])} key frames')
