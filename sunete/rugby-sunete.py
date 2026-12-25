# Run from a folder with ref/<name>.wav (the model clips, for loudness and tone) or without it: python3 rugby-sunete.py 7
"""Our own stadium crowd sounds for Rugby de buzunar, made from scratch (no recordings):
many synthetic voices (a glottal pulse through vowel formants), hand claps, whistles, a stadium reverb.
Writes out/<name>.wav at 24 kHz mono, normalised like the reference clips (peak ~0.85)."""
import numpy as np, scipy.signal as sg, scipy.io.wavfile as wav, os, sys

FS = 32000
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
VOW = {  # formants (Hz) for an adult male; a female voice is scaled by ~1.17
    'a': [730, 1090, 2440, 3400], 'o': [570, 840, 2410, 3300], 'u': [320, 870, 2240, 3300],
    'e': [530, 1840, 2480, 3500], 'ae': [660, 1720, 2410, 3400], 'oh': [500, 800, 2500, 3300], 'ey': [480, 2000, 2600, 3500]}
BW = [80, 90, 130, 200]

def smooth_noise(n, cut, amp):
    """slowly wandering noise (for jitter, vibrato, drifting loudness)"""
    k = max(1, int(FS / cut)); m = n // k + 3
    pts = rng.standard_normal(m) * amp
    return np.interp(np.arange(n) / k, np.arange(m), pts)[:n]

def glottal(f0):
    """Rosenberg glottal pulses following the pitch curve f0 (array), differentiated for lip radiation, plus breath"""
    ph = np.cumsum(f0 / FS); fr = ph % 1.0
    op, cl = .32, .09
    g = np.where(fr < op, .5 * (1 - np.cos(np.pi * fr / op)), np.where(fr < op + cl, np.cos(np.pi / 2 * (fr - op) / cl), 0.0))
    d = np.diff(g, prepend=0.0)
    breath = rng.standard_normal(len(f0)) * .09 * (g + .25)
    return d * 4 + breath

def formant(x, fs_list, scale=1.0):
    y = np.zeros_like(x)
    for i, (f, b) in enumerate(zip(fs_list, BW)):
        f = f * scale; r = np.exp(-np.pi * b / FS); th = 2 * np.pi * f / FS
        a = [1, -2 * r * np.cos(th), r * r]; gain = (1 - r) * [1, .9, .6, .35][i] * 6
        y += sg.lfilter([gain], a, x)
    return y

def voice(n, start, dur, vowel, f0a, f0b, female, loud=1.0, attack=.12, release=.5, glide_shape=1.0):
    """one person: a vowel from start for dur seconds, pitch moving from f0a to f0b"""
    out = np.zeros(n); s = int(start * FS); L = int(dur * FS)
    if s >= n or L < 200: return out
    L = min(L, n - s); t = np.linspace(0, 1, L) ** glide_shape
    f0 = (f0a + (f0b - f0a) * t) * (1 + smooth_noise(L, 6, .012) + .006 * np.sin(2 * np.pi * rng.uniform(4.5, 6.5) * np.arange(L) / FS))
    src = glottal(f0)
    v = formant(src, VOW[vowel], 1.17 if female else 1.0)
    env = np.minimum(1, np.arange(L) / (attack * FS)) * np.minimum(1, (L - np.arange(L)) / (release * FS))
    env *= 1 + smooth_noise(L, 3, .18)
    out[s:s + L] = v * np.clip(env, 0, None) * loud
    return out

def crowd(n, events):
    """events: list of dicts with count, t0 (onset centre), spread, dur, vowels, pitch move, loudness"""
    mix = np.zeros(n)
    for e in events:
        for _ in range(e['count']):
            fem = rng.random() < e.get('fem', .3)
            base = rng.uniform(190, 290) if fem else rng.uniform(95, 165)
            st = abs(e['t0'] + rng.normal(0, e['spread']))
            du = max(.2, e['dur'] * rng.uniform(.7, 1.25))
            m0, m1 = e['pitch']
            v = rng.choice(e['vowels'])
            mix += voice(n, st, du, v, base * m0 * rng.uniform(.95, 1.05), base * m1 * rng.uniform(.93, 1.07), fem, e['loud'] * rng.uniform(.5, 1.1),
                         attack=e.get('attack', .12), release=e.get('release', .5), glide_shape=e.get('shape', 1.0))
    return mix

def claps(n, t0, t1, people, rate=(3.5, 6), loud=1.0, fade=1.0):
    """hand claps: noise grains at each person's rhythm, between t0 and t1"""
    bands = [(900, 1500), (1200, 2200), (1600, 3000), (700, 1300)]
    grain_len = int(.03 * FS); out = np.zeros(n)
    for lo, hi in bands:
        imp = np.zeros(n)
        for _ in range(people // len(bands)):
            r = rng.uniform(*rate); t = t0 + rng.uniform(0, 1 / r)
            while t < t1:
                i = int(t * FS)
                if i < n:
                    pos = (t - t0) / max(.01, t1 - t0)
                    imp[i] += rng.uniform(.5, 1) * (1 - pos * (1 - fade)) * min(1, (t - t0) / .7)
                t += 1 / r * rng.uniform(.9, 1.1)
        b, a = sg.butter(2, [lo / (FS / 2), hi / (FS / 2)], 'band')
        g = sg.lfilter(b, a, rng.standard_normal(grain_len)) * np.exp(-np.arange(grain_len) / (FS * rng.uniform(.004, .009)))
        out += sg.fftconvolve(imp, g)[:n]
    return out * loud

def whistle(n, start, dur, f, loud=1.0, kind='long'):
    out = np.zeros(n); s = int(start * FS); L = int(dur * FS)
    if s >= n: return out
    L = min(L, n - s); tt = np.arange(L) / FS
    if kind == 'wolf':   # the two-note "fiu-fiuuu"
        half = L // 3; fr = np.concatenate([np.linspace(f * .7, f * 1.25, half), np.linspace(f * .8, f * 1.3, L - half - half // 2) , np.linspace(f * 1.3, f * .75, half // 2)])[:L]
        if len(fr) < L: fr = np.pad(fr, (0, L - len(fr)), 'edge')
        gate = np.ones(L); gate[half - int(.04 * FS):half + int(.06 * FS)] = 0
    else:
        fr = f * (1 + .02 * np.sin(2 * np.pi * 5.5 * tt)) * np.linspace(1, rng.uniform(.95, 1.1), L); gate = np.ones(L)
    ph = 2 * np.pi * np.cumsum(fr) / FS
    env = np.minimum(1, tt / .03) * np.minimum(1, (L - np.arange(L)) / (.08 * FS)) * gate
    env = np.convolve(env, np.ones(200) / 200, 'same')
    out[s:s + L] = (np.sin(ph) + .15 * rng.standard_normal(L) * .3) * env * loud
    return out

def pink(n, amp):
    x = rng.standard_normal(n); b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]; a = [1, -2.494956002, 2.017265875, -0.522189400]
    return sg.lfilter(b, a, x) * amp

def reverb(x, rt=1.6, wet=.45, pre=.03):
    """a big open stadium: a few early echoes off the stands, then a long diffuse tail"""
    L = int(rt * FS); t = np.arange(L) / FS
    ir = rng.standard_normal(L) * np.exp(-6.9 * t / rt)
    b, a = sg.butter(1, 3500 / (FS / 2)); ir = sg.lfilter(b, a, ir)
    ir[:int(pre * FS)] = 0
    for d, g in [(.011, .5), (.023, .35), (.041, .3), (.067, .22)]: ir[int(d * FS)] += g * 8
    ir /= np.sqrt((ir ** 2).sum())
    y = sg.fftconvolve(x, ir)[:len(x)]
    return x * (1 - wet) + y * wet * 3

def match(x, name):
    """shape our sound's average spectrum like the reference clip's (an EQ, limited to ±14 dB)"""
    try: fr, r = wav.read(f'ref/{name}.wav')
    except Exception: return x
    r = r.astype(float); r = sg.resample_poly(r, 4, 3)
    f, Pr = sg.welch(r, FS, nperseg=4096); _, Px = sg.welch(x, FS, nperseg=4096)
    g = np.sqrt((Pr / Pr.sum()) / (Px / Px.sum() + 1e-20)); g = np.clip(g, 10 ** (-14 / 20), 10 ** (14 / 20))
    g = np.convolve(g, np.ones(9) / 9, 'same'); g[0] = g[1]
    h = sg.firwin2(1023, f / (FS / 2), g)
    return sg.fftconvolve(x, h)[511:511 + len(x)]

def loud_like(y, name):
    """as loud as the reference (same RMS), the peaks kept under 0.95"""
    try: _, r = wav.read(f'ref/{name}.wav'); tr = np.sqrt(np.mean((r.astype(float) / 32768) ** 2))
    except Exception: tr = .13
    y = y * tr / np.sqrt(np.mean(y ** 2))
    return np.where(np.abs(y) > .8, np.sign(y) * (.8 + .15 * np.tanh((np.abs(y) - .8) / .15)), y)

def finish(x, name, tail_fade=.6):
    x = match(x, name)
    b, a = sg.butter(2, 110 / (FS / 2), 'high'); x = sg.lfilter(b, a, x)
    b, a = sg.butter(2, 6500 / (FS / 2)); x = sg.lfilter(b, a, x)
    f = int(tail_fade * FS); x[-f:] *= np.linspace(1, 0, f) ** 1.5
    x[:int(.01 * FS)] *= np.linspace(0, 1, int(.01 * FS))
    x = np.tanh(x / np.abs(x).max() * 1.4) ; x = x / np.abs(x).max() * .85
    y = sg.resample_poly(x, 3, 4)  # 32 kHz -> 24 kHz
    y = loud_like(y, name)
    os.makedirs('out', exist_ok=True)
    wav.write(f'out/{name}.wav', 24000, (y * 32767).astype(np.int16))
    print(name, round(len(y) / 24000, 2), 's')

def cheer(name, secs, peak_t, size=1.0, whistles=3, clap_people=120, roar=False):
    n = int(secs * FS)
    ev = [  # the big shout, then voices that hang on, then scattered yells
        dict(count=int(90 * size), t0=peak_t, spread=.3, dur=secs * .45, vowels=['a', 'ae', 'e', 'o'], pitch=(1.5, 1.8), loud=1.0, attack=.25, release=1.2, fem=.4),
        dict(count=int(40 * size), t0=peak_t + .3, spread=.5, dur=1.0, vowels=['ey', 'e', 'a', 'oh'], pitch=(1.6, 1.3), loud=.8, attack=.05, release=.3, fem=.4),
        dict(count=int(30 * size), t0=peak_t + secs * .35, spread=secs * .15, dur=.6, vowels=['ey', 'a', 'oh'], pitch=(1.5, 1.2), loud=.55, attack=.04, release=.25),
    ]
    if roar: ev.append(dict(count=60, t0=peak_t - .1, spread=.12, dur=secs * .6, vowels=['a', 'o'], pitch=(1.2, 1.55), loud=.9, attack=.15, release=2, fem=.25))
    x = crowd(n, ev)
    x = x / np.abs(x).max()
    x += claps(n, peak_t + .2, secs - .3, clap_people, loud=.9 * size, fade=.25) / (np.abs(claps(int(FS * 1), 0, .9, clap_people)).max() + 1e-9) * .5
    for _ in range(whistles):
        st = peak_t + rng.uniform(.1, secs * .5)
        x += whistle(n, st, rng.uniform(.5, 1.3), rng.uniform(1700, 2800), .12, rng.choice(['long', 'wolf']))
    x += pink(n, .02)
    x = reverb(x, 1.8, .5)
    env = np.ones(n); s = int(max(0, peak_t - .4) * FS); env[:s] = np.linspace(.15, 1, s) if s else 1
    finish(x * env, name, tail_fade=secs * .35)

def reaction(name, secs, vowels, pitch, shape, count=110, release=1.5):
    n = int(secs * FS)
    x = crowd(n, [dict(count=count, t0=.25, spread=.12, dur=secs * .7, vowels=vowels, pitch=pitch, loud=1, attack=.2, release=release, shape=shape, fem=.35),
                  dict(count=25, t0=.4, spread=.3, dur=secs * .4, vowels=vowels, pitch=(pitch[0] * 1.1, pitch[1] * 1.05), loud=.5, attack=.15, release=.8)])
    x = x / np.abs(x).max() + pink(n, .02)
    finish(reverb(x, 1.7, .5), name, tail_fade=secs * .4)

def murmur(name, secs, people=70, seed_shift=0):
    """the stands between the big moments: everybody talking at once, far away, as a seamless loop"""
    n = int((secs + 2) * FS); x = np.zeros(n)
    for _ in range(people):
        fem = rng.random() < .35; base = rng.uniform(190, 260) if fem else rng.uniform(100, 150); t = rng.uniform(-.5, 1)
        loud = rng.uniform(.3, 1)
        while t < secs + 2:
            syl = rng.uniform(.09, .22)
            if rng.random() < .82:
                x += voice(n, max(0, t), syl, rng.choice(list(VOW)), base * rng.uniform(.9, 1.15), base * rng.uniform(.85, 1.1), fem, loud, attack=.02, release=.05)
            t += syl + (rng.uniform(.25, .9) if rng.random() < .15 else rng.uniform(0, .05))
    x = x / np.abs(x).max() + pink(n, .05)
    x = reverb(x, 2.0, .65)
    # a seamless loop: the 2 extra seconds are faded over the start
    L = int(secs * FS); k = n - L; y = x[:L].copy(); fade = np.linspace(0, 1, k)
    y[:k] = y[:k] * fade + x[L:] * (1 - fade)
    b, a = sg.butter(2, 110 / (FS / 2), 'high'); y = sg.lfilter(b, a, y)
    y = match(y, name); y = y / np.abs(y).max() * .8
    os.makedirs('out', exist_ok=True)
    wav.write(f'out/{name}.wav', 24000, (loud_like(sg.resample_poly(y, 3, 4), name) * 32767).astype(np.int16)); print(name, secs, 's loop')

which = sys.argv[2:] or ['try', 'cA', 'cB', 'cC', 'cD', 'sA', 'sB', 'sC', 'mur1', 'mur2']
for w in which:
    if w == 'try': cheer('try', 11.3, .6, 1.3, whistles=6, clap_people=200, roar=True)
    if w == 'cA': cheer('cA', 10.2, 1.2, 1.0, 4, 150)
    if w == 'cB': cheer('cB', 7.0, 1.6, .8, 2, 110)
    if w == 'cC': cheer('cC', 6.2, .5, .9, 3, 120)
    if w == 'cD': cheer('cD', 5.7, .3, .9, 2, 100)
    if w == 'sA': reaction('sA', 4.4, ['a', 'ae'], (1.1, 1.45), .7)        # "aaah!" rising: excitement
    if w == 'sB': reaction('sB', 4.5, ['u', 'o'], (1.35, 1.0), 1.4)        # "oooh" falling: a near miss
    if w == 'sC': reaction('sC', 4.0, ['oh', 'o', 'a'], (1.2, .78), 1.0, 120, 1.0)  # groan / "aww"
    if w == 'mur1': murmur('mur1', 10.0, 70)
    if w == 'mur2': murmur('mur2', 10.5, 60)
