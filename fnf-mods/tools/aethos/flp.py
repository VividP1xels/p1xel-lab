"""Writes the song as an FL Studio 20.8+ project.

The playlist plays the song from one audio clip per instrument and voice. Every part is
also there as a pattern of editable notes on its own sampler channel (on muted playlist
tracks), so sounds can be swapped. Two projects from PyFLP's test files (GPL-3, kept in
aethos-private/fl, not in git) serve as the blank to fill in.
"""
import struct

PPQ = 96


def read(path):
    b, p, out = open(path, "rb").read(), 22, []
    while p < len(b):
        e = b[p]
        p += 1
        if e < 192:
            n = (1, 2, 4)[e // 64]
            v = int.from_bytes(b[p:p + n], "little")
            p += n
        else:
            n = s = 0
            while True:
                c = b[p]
                p += 1
                n |= (c & 127) << s
                s += 7
                if c < 128:
                    break
            v = b[p:p + n]
            p += n
        out.append((e, v))
    return out


def write(path, events, channels):
    body = bytearray()
    for e, v in events:
        body.append(e)
        if e < 192:
            body += int(v).to_bytes((1, 2, 4)[e // 64], "little")
        else:
            n = len(v)
            while n > 127:
                body.append(n & 127 | 128)
                n >>= 7
            body.append(n)
            body += v
    with open(path, "wb") as f:
        f.write(b"FLhd" + struct.pack("<IHHH", 6, 0, channels, PPQ) + b"FLdt" + struct.pack("<I", len(body)) + body)


def text(s):
    return (s + "\0").encode("utf-16le")


def split(events):
    """The channel sections of a project."""
    at = [i for i, (e, _) in enumerate(events) if e == 64]
    end = next(i for i, (e, _) in enumerate(events) if e == 99)
    out = []
    for a, b in zip(at, at[1:] + [end]):
        seg = events[a:b]
        last = max(i for i, (e, _) in enumerate(seg) if e in (20, 196))
        out.append(seg[:last + 1])
    return out


def channel(seg, iid, name, sample, color, insert):
    out = []
    for e, v in seg:
        if e == 64:
            v = iid
        elif e == 203:
            v = text(name)
        elif e == 128:
            v = color
        elif e == 22:
            v = insert
        elif e == 196:
            v = text(sample)
        elif e == 145:
            v = 0                                                 # the blank has just one channel group
        out.append((e, v))
    if 196 not in [e for e, _ in out]:
        i = next(i for i, (e, _) in enumerate(out) if e == 20)
        out.insert(i + 1, (196, text(sample)))
    return out


def project(path, blank, full, title, bpm, clips, parts, markers, seconds):
    """clips: [(name, file, colour)]; parts: [(name, one-shot file, colour, [(16th, len, key, vel)])]."""
    E, samples = read(blank), split(read(full))
    audio = next(s for s in samples if dict(s).get(21) == 4 and 196 in dict(s))
    sampler = next(s for s in samples if dict(s).get(21) == 0 and dict(s).get(203) == text("Sampler"))
    first = next(i for i, (e, _) in enumerate(E) if e == 65)
    arr = next(i for i, (e, _) in enumerate(E) if e == 99)
    mix = next(i for i, (e, _) in enumerate(E) if e == 100)
    step = PPQ // 4
    head = []
    for e, v in E[:first]:
        v = {156: round(bpm * 1000), 194: text(title), 9: 1}.get(e, v)
        head.append((e, v))
    chans, n = [], len(clips)
    for i, (name, file, col) in enumerate(clips):
        chans.append(channel(audio, i, name, file, col, i + 1))
    for i, (name, file, col, _) in enumerate(parts):
        chans.append(channel(sampler, n + i, name + " (notes)", file, col, n + i + 1))
    pats, names, items = [], [], []
    for i, (name, _, col, notes) in enumerate(parts):
        raw = b"".join(struct.pack("<IHHIHHBBBBBBBB", round(t * step), 0x4000, n + i, max(1, round(ln * step)), int(key), 0, 120, 0, 64, 0, 64,
                                   max(1, min(127, round(vel * 100))), 128, 128) for t, ln, key, vel in sorted(notes))
        pats += [(65, i + 1), (224, raw)]
        names += [(65, i + 1), (193, text(name)), (150, col), (157, 0xFFFFFFFF), (158, 0xFFFFFFFF), (164, 0)]
    ticks = round(seconds * bpm / 60 * PPQ)
    for i in range(n):
        items.append(struct.pack("<IHHIHHHHIff", 0, 0x5000, i, ticks, 499 - i, 0, 120, 64, 0x80806440, -1., -1.))
    for i, (_, _, _, notes) in enumerate(parts):
        ln = int(-(-max(t + l for t, l, _, _ in notes) // 16) * 16 * step)
        items.append(struct.pack("<IHHIHHHH4sI4s", 0, 0x5000, 0x5000 + i + 1, ln, 499 - n - 1 - i, 0, 120, 64, b"\x40\x64\x80\x80", 0xFFFFFFFF, b"\xff" * 4))
    assert len(items) * 32 % 60, "playlist size could be read as FL 21's longer format"
    body = []
    track = 0
    for e, v in E[arr:mix]:
        if e == 99:
            track = 0
        if e == 233:
            v = b"".join(items)
            body.append((e, v))
            for bar, label in markers:
                body += [(148, bar * 4 * PPQ), (33, 4), (34, 4), (205, text(label))]
            continue
        if e in (148, 33, 34, 205, 239):
            continue
        if e == 238:
            if track > n and track <= n + len(parts):           # the note patterns sit on muted tracks
                v = v[:12] + b"\0" + v[13:]
            label = clips[track][0] if track < n else "notes (muted): " + parts[track - n - 1][0] if 0 <= track - n - 1 < len(parts) else None
            body.append((e, v))
            if label:
                body.append((239, text(label)))
            track += 1
            continue
        body.append((e, v))
    tail, insert = [], 0
    for e, v in E[mix:]:
        if e == 236:
            if 1 <= insert <= n:
                tail.append((204, text(clips[insert - 1][0])))
            insert += 1
        tail.append((e, v))
    # FL's own order: notes, first channel, pattern names, other channels, playlist, mixer
    rest = [x for x in E[first:next(i for i, (e, _) in enumerate(E) if e == 64)] if x[0] == 226]
    events = head + pats + rest + chans[0] + names + [x for c in chans[1:] for x in c] + body + tail
    write(path, events, len(chans))
