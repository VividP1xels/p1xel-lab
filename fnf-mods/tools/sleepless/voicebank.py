"""Sung vowels from a real recorded voice, for the BF and Shadow BF chromatics.

1. MBROLA (a diphone synthesizer built from recordings of real speakers)
   speaks each vowel, held for a few seconds, on a flat pitch.
2. WORLD (a vocoder) splits that into the voice's spectral envelope (the
   shape of the mouth and throat) and its breathiness.
3. The envelope is re-sung at any pitch with a natural pitch curve
   (a small scoop in, a delayed vibrato, micro-jitter), extended up to
   20 kHz, and warped to give each character their own throat:
     bf      US2 voice, smaller/brighter throat, "b" onset (bah, bee...),
             pressed and punchy.
     shadow  Boyfriend's voice, but deeper: the same "b" onset and punch with a
             bigger throat, sung lower, a little rougher and breathier.

Output is 48 kHz float; callers decide the bit depth.

MBROLA voices are free to use for non-commercial work (see the licence
copied into the chromatic packs): don't sell anything made with them.
"""
import functools
import os
import subprocess
import tempfile

import numpy as np
import pyworld as pw
from scipy.signal import butter, resample_poly, sosfilt

SR = 48000
SRC_SR = 16000
FP = 5.0                      # WORLD frame period, ms
MB = "/usr/share/mbrola"

PHONE = {"ee": "i", "ih": "I", "eh": "E", "aa": "{", "ah": "A", "aw": "O", "uh": "V", "oh": "@U",
         "oo": "u", "er": "r=", "eye": "AI", "ay": "EI", "ow": "aU", "oy": "OI"}
GLIDES = {"oh", "eye", "ay", "ow", "oy"}      # vowels that move: time-scale the whole thing

PROFILES = {
    "bf": dict(voice="us2", src_f0=125, warp=1.16, onset="b", vib=(5.7, 0.16, 0.22), scoop=-0.35,
               jitter=0.0025, air=0.28, whisper=0.0, double=0.0, presence=3.0, drive=1.3, tilt=0.0,
               ext=(-6.0, 14.0)),
    # Boyfriend's voice, but deeper: the same "b" and punch, a bigger throat
    # (lower vowels), sung lower, a little rougher and breathier
    "shadow": dict(voice="us2", src_f0=115, warp=0.98, onset="b", vib=(5.3, 0.14, 0.26), scoop=-0.3,
                   jitter=0.003, air=0.35, whisper=0.05, double=0.0, presence=2.0, drive=1.45, tilt=-0.3,
                   ext=(-5.0, 13.0)),
}
_rng = np.random.default_rng(7)


def available():
    return os.path.exists(os.path.join(MB, "us2", "us2")) and os.path.exists(os.path.join(MB, "us3", "us3"))


@functools.lru_cache(maxsize=None)
def analyse(who, vowel):
    """WORLD analysis of one held vowel (cached): onset frames + vowel frames."""
    P = PROFILES[who]
    ph = PHONE[vowel]
    f0 = P["src_f0"]
    lines = ["_ 60"]
    if P["onset"]:
        lines.append(f"{P['onset']} 55")
    hold = 3200
    lines.append(f"{ph} {hold} 0 {f0} 100 {f0}")
    lines.append("_ 60")
    with tempfile.TemporaryDirectory() as tmp:
        pho, wav = os.path.join(tmp, "v.pho"), os.path.join(tmp, "v.wav")
        with open(pho, "w") as f:
            f.write("\n".join(lines) + "\n")
        subprocess.run(["mbrola", os.path.join(MB, P["voice"], P["voice"]), pho, wav], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import wave
        with wave.open(wav) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    _f0, t = pw.dio(x, SRC_SR, frame_period=FP, f0_floor=60, f0_ceil=400)
    _f0 = pw.stonemask(x, _f0, t, SRC_SR)
    sp = pw.cheaptrick(x, _f0, t, SRC_SR)
    ap = pw.d4c(x, _f0, t, SRC_SR)
    voiced = np.where(_f0 > 0)[0]
    a, b = voiced[0], voiced[-1]
    start = int(60 / FP)                      # end of the leading silence
    if P["onset"]:
        # the "b" burst, plus 40 ms of the lips opening into the vowel
        return dict(sp=sp, ap=ap, onset=(start, a + 8), unvoiced=a - start, vowel=(a + 8, b - 4))
    return dict(sp=sp, ap=ap, onset=(a, a), unvoiced=0, vowel=(a + 6, b - 4))


def _interp_rows(x_new, x_old, rows):
    """np.interp along the last axis of a 2-D array."""
    i = np.clip(np.searchsorted(x_old, x_new) - 1, 0, len(x_old) - 2)
    w = (x_new - x_old[i]) / (x_old[i + 1] - x_old[i])
    return rows[:, i] * (1 - w) + rows[:, i + 1] * w


def _extend(env_db, warp, nbins_out, tilt_db, ext=(-6.0, 14.0)):
    """Map a 16 kHz envelope (frames x 513 bins, dB) onto 48 kHz bins, warping
    frequency by `warp` and extending above the source band with a roll-off."""
    f_src = np.linspace(0, SRC_SR / 2, env_db.shape[-1])
    f_out = np.linspace(0, SR / 2, nbins_out)
    src_f = f_out / warp
    top = SRC_SR / 2 * 0.94
    inside = _interp_rows(np.minimum(src_f, top), f_src, env_db)
    ref = env_db[:, (f_src > 4000) & (f_src < top)].mean(-1, keepdims=True) + ext[0]
    over = np.maximum(src_f / top, 1.0)
    ext = ref - ext[1] * np.log2(over)[None]
    w = np.clip((src_f - top * 0.6) / (top * 0.4), 0, 1)[None] ** 1.5
    out = inside * (1 - w) + ext * w
    return out + (tilt_db * np.log2(np.maximum(f_out, 100) / 1000))[None]


def _frames(seq, n, glide):
    """n frames from a vowel's frame sequence: natural start, then either the
    whole thing time-scaled (glides) or the steady middle stretched."""
    m = len(seq)
    if glide:
        idx = np.linspace(0, m - 1, n)
    else:
        head = min(n, int(0.08 * 1000 / FP), m // 4)
        rest = n - head
        mid = np.linspace(head, m - 1, max(rest, 1)) if rest > 0 else np.array([])
        idx = np.concatenate([np.arange(head), mid])[:n]
    i0 = np.floor(idx).astype(int)
    i1 = np.minimum(i0 + 1, m - 1)
    fr = (idx - i0)[:, None]
    return seq[i0] * (1 - fr) + seq[i1] * fr


def _smooth_noise(n, cutoff_hz, fs):
    x = _rng.standard_normal(n + 64)
    sos = butter(2, min(cutoff_hz / (fs / 2), 0.99), output="sos")
    x = sosfilt(sos, x)[64:]
    return x / (np.abs(x).max() + 1e-9)


def sing(midi, vowel, length=1.8, who="shadow", sr=SR):
    P = PROFILES[who]
    A = analyse(who, vowel)
    fs_frames = 1000 / FP
    n = max(int(length * fs_frames), 8)
    o0, o1 = A["onset"]
    v0, v1 = A["vowel"]
    on_n = min(o1 - o0, n // 3) if P["onset"] else 0
    sp_src = np.log(np.maximum(A["sp"], 1e-16)) * (10 / np.log(10))
    # light smoothing over time hides the joins between recorded pieces
    from scipy.ndimage import uniform_filter1d
    sp_src = uniform_filter1d(sp_src, 5, axis=0)
    ap_src = A["ap"]
    sp_v = _frames(sp_src[v0:v1], n - on_n, vowel in GLIDES)
    ap_v = _frames(ap_src[v0:v1], n - on_n, vowel in GLIDES)
    if on_n:
        sp_v = np.concatenate([sp_src[o0:o0 + on_n], sp_v])
        ap_v = np.concatenate([ap_src[o0:o0 + on_n], ap_v])

    fft = pw.get_cheaptrick_fft_size(SR)
    nb = fft // 2 + 1
    sp_db = _extend(sp_v, P["warp"], nb, P["tilt"], P["ext"])
    # breathiness above the source band rises toward pure air
    f_out = np.linspace(0, SR / 2, nb)
    ap_lo = _interp_rows(np.minimum(f_out / P["warp"], SRC_SR / 2 * 0.94),
                         np.linspace(0, SRC_SR / 2, ap_v.shape[1]), ap_v)
    hi = np.clip((f_out - 6500) / 9000, 0, 1) * P["air"]
    ap = np.clip(np.maximum(ap_lo, hi[None]), 0.001, 0.999)

    # pitch curve
    t = np.arange(n) / fs_frames
    base = 440.0 * 2 ** ((midi - 69) / 12)
    rate, depth, delay = P["vib"]
    semis = P["scoop"] * np.exp(-t / 0.05)
    semis += depth * np.sin(2 * np.pi * (rate + 0.3 * _rng.random()) * t + _rng.random() * 6) * \
        np.clip((t - delay) / 0.3, 0, 1)
    semis += 0.02 * _smooth_noise(n, 3, fs_frames)
    f0 = base * 2 ** (semis / 12) * (1 + P["jitter"] * _rng.standard_normal(n))
    if on_n:
        f0[: min(A["unvoiced"], on_n)] = 0             # the "b" closure is unvoiced

    # singers lift the low end on high notes so F1 sits under the pitch
    lift = np.clip((base - 300) / 400, 0, 1)
    if lift > 0:
        sp_db += (6 * lift * np.exp(-((f_out - base * 1.2) / 300) ** 2))[None]
    sp = 10 ** (sp_db / 10)

    f0 = np.ascontiguousarray(f0, np.float64)
    sp = np.ascontiguousarray(sp, np.float64)
    ap = np.ascontiguousarray(ap, np.float64)
    y = pw.synthesize(f0, sp, ap, SR, FP)
    if P["double"]:
        f0d = np.ascontiguousarray(f0 * 2 ** (0.09 / 12))
        y2 = pw.synthesize(f0d, sp, ap, SR, FP)
        d = int(0.018 * SR)
        y[d:] += P["double"] * y2[: len(y) - d]
    if P["whisper"]:
        yw = pw.synthesize(f0, sp, np.ascontiguousarray(np.full_like(ap, 0.999)), SR, FP)
        y += P["whisper"] * yw / (np.abs(yw).max() + 1e-9) * np.abs(y).max()

    # tone: presence (2-5 kHz) up or down, a little drive, then even level
    band = sosfilt(butter(2, [2000, 5000], "bandpass", fs=SR, output="sos"), y)
    y = y + (10 ** (P["presence"] / 20) - 1) * band
    y = sosfilt(butter(2, 60, "highpass", fs=SR, output="sos"), y)
    y = np.tanh(y / (np.abs(y).max() + 1e-9) * P["drive"]) / np.tanh(P["drive"])
    m = len(y)
    tt = np.arange(m) / SR
    att = 0.006 if P["onset"] else 0.04
    rel = min(0.12, length * 0.25)
    env = np.clip(tt / att, 0, 1) * np.clip((length - tt) / rel, 0, 1)
    y = y[: m] * env
    y = y[: int(length * SR)]
    a, b = int(min(0.1, length * 0.2) * SR), int(length * 0.8 * SR)
    rms = np.sqrt(np.mean(y[a:max(b, a + 1)] ** 2)) + 1e-9
    y *= 0.14 / rms
    pk = np.abs(y).max()
    if pk > 0.89:
        y *= 0.89 / pk
    if sr != SR:
        g = np.gcd(sr, SR)
        y = resample_poly(y, sr // g, SR // g)
    return y
