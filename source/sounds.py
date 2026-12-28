#!/usr/bin/python3
"""Draws the Sarovar sounds from plain sine waves: small bells and drops over water. Needs ffmpeg; the results are shipped."""
import math, os, random, struct, subprocess, sys, wave
O = os.path.dirname(os.path.realpath(__file__)) + '/sounds'; os.makedirs(O, exist_ok=True); R = 44100
def bell(f, at, amp, long): return [(f * k, at, amp * a, long * d) for k, a, d in ((1, 1, 1), (2.004, .32, .55), (2.99, .12, .3), (5.02, .035, .14))]
def drop(f, at, amp): return ('drop', f, at, amp)
SOUNDS = dict(
    notify=(1.5, bell(587.33, 0, .5, .5) + bell(880, .13, .42, .55), []),
    charge=(1.5, bell(440, 0, .4, .45) + bell(554.37, .11, .36, .45) + bell(659.26, .22, .36, .55), []),
    unplug=(1.1, bell(554.37, 0, .36, .35) + bell(440, .12, .36, .45), []),
    volume=(.22, [], [drop(620, 0, .34)]),
    done=(2.6, bell(440, 0, .42, .9) + bell(659.26, .30, .36, .9) + bell(880, .60, .3, 1.0), [drop(520, 0, .12)]))
for name, (sec, tones, drops) in SOUNDS.items():
    n = int(sec * R); y = [0.0] * n
    for f, at, amp, d in tones:
        for i in range(int(at * R), n):
            t = i / R - at; y[i] += amp * min(1, t / .006) * math.exp(-t / d * 3.2) * math.sin(2 * math.pi * f * t)
    for _, f, at, amp in drops:
        ph = 0
        for i in range(int(at * R), min(n, int((at + .2) * R))):
            t = i / R - at; ph += 2 * math.pi * (f * (1 + .9 * min(1, t / .05))) / R; y[i] += amp * min(1, t / .003) * math.exp(-t * 34) * math.sin(ph)
    top = max(map(abs, y)); k = .34 / top; fade = int(.05 * R)
    pcm = b''.join(struct.pack('<h', int(32000 * v * k * min(1, (n - i) / fade))) for i, v in enumerate(y))
    w = wave.open(f'{O}/{name}.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(pcm); w.close()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{O}/{name}.wav', '-map_metadata', '-1', '-fflags', '+bitexact', '-c:a', 'libvorbis', '-q:a', '4', f'{O}/{name}.oga'], check=True); os.remove(f'{O}/{name}.wav')
