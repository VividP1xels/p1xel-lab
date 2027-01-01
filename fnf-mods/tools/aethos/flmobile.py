#!/usr/bin/env python3
"""Writes .dwp instruments that FL Studio Mobile's DirectWave can load (used by flsong.py)."""
import os
import struct

import dwp
import track as T

PRIV = os.path.dirname(T.VOICES)
LOUD = .62                                                        # instruments against the untouched voice samples
NOTE = ("C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B")


def chunk(t, d):
    return struct.pack("<IQ", t, len(d)) + d


def save_bank(path, name, template, notes):
    """notes: {key: int16 stereo, or None to keep that zone's own sound}, in the template's zones order."""
    b = open(template, "rb").read()
    top = list(dwp.chunks(b, 90, len(b)))
    zones = [d for t, d in top if t == 3]
    made = []
    for i, (key, x) in enumerate(notes):
        z, src = b"", zones[i % len(zones)]
        for t, d in dwp.chunks(src, 0, len(src)):
            label = f"{name}_{NOTE[key % 12]}{key // 12}"
            if t == 0x1f4:
                d = bytes([key, key, key]) + d[3:]
            elif t == 0x1f5:
                d = label.encode()
            elif t == 0x1f6:
                d = (label + ".wav").encode()
            elif t == 0x1f7 and x is not None:
                d = struct.pack("<IIIIfIIIII", len(x), 0, 2, 4, 44100., 0, 0, len(x) - 1, 0, 16)
            elif t == 0x205 and x is not None:
                d = bytes(128 * 4) + x.astype("<i2").tobytes() + bytes(384 * 4)
            z += chunk(t, d)
        made.append(chunk(3, z))
    body, done = b"", False
    for t, d in top:
        if t == 3:
            body += b"" if done else b"".join(made)
            done = True
            continue
        body += chunk(t, name.encode() if t == 0x66 else (name + ".dwp").encode() if t == 0x67 else d)
    head = bytearray(b[:90])
    struct.pack_into("<I", head, 40, 90 + len(body) - 48)
    struct.pack_into("<I", head, 74, len(made))
    with open(path, "wb") as f:
        f.write(bytes(head) + body)
