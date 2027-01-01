"""Reads the voice samples out of FL Studio DirectWave (.dwp) monolithic banks."""
import struct

import numpy as np


def chunks(b, p, end):
    while p + 12 <= end:
        t, n = struct.unpack_from("<IQ", b, p)
        if p + 12 + n > end:
            return
        yield t, b[p + 12:p + 12 + n]
        p += 12 + n


def load(path):
    """{midi key: dict(name, sr, loop, x)}; x is float stereo, shape (n, 2)."""
    b = open(path, "rb").read()
    assert b[:4] == b"DwPr", "not a DirectWave bank"
    out = {}
    for t, z in chunks(b, 90, len(b)):
        if t != 3:
            continue
        c = {}
        for k, v in chunks(z, 0, len(z)):
            c.setdefault(k, v)
        frames, _, ch, width = struct.unpack_from("<4I", c[0x1f7])
        sr = struct.unpack_from("<f", c[0x1f7], 16)[0]
        x = np.frombuffer(c[0x205], "<i2").reshape(-1, 2).astype(np.float32) / 32768
        out[c[0x1f4][0]] = dict(name=c[0x1f5].decode("latin1"), sr=int(sr), frames=frames, fmt=(ch, width),
                                loop=struct.unpack_from("<2I", c[0x1f7], 20), x=x, tune=c[0x1f4][3:].hex())
    return out
