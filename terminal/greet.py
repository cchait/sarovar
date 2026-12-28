#!/usr/bin/python3
"""The terminal's opening: the lotus lake at this hour, a greeting and a fortune (read from standard input).
greet.py [--hour N] [--width N]"""
import os, re, sys, time, unicodedata
HERE = os.path.dirname(os.path.realpath(__file__)); A = sys.argv
arg = lambda n, d: int(A[A.index(n) + 1]) if n in A else d
rgb = lambda c, s, x='': f'\x1b[{x}38;2;{c}m{s}\x1b[0m'
COPPER, ROSE, JADE, CREAM, DIM = '226;170;130', '242;174;181', '143;211;182', '236;228;212', '110;150;141'
now = time.localtime(); h = arg('--hour', now.tm_hour)
try: cols = os.get_terminal_size(1).columns
except OSError: cols = 100
cols = arg('--width', cols)
look = 'dawn' if 5 <= h < 8 else 'day' if 8 <= h < 17 else 'dusk' if 17 <= h < 19 else 'night'
hello = 'Good morning' if 4 <= h < 12 else 'Good afternoon' if 12 <= h < 17 else 'Good evening' if 17 <= h < 23 else 'Still up'
wide = lambda s: sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in s)
def wrap(s, w):
    out, line = [], ''
    for word in s.split():
        while wide(word) > w: out += [line] if line else []; line = ''; out.append(word[:w]); word = word[w:]
        if line and wide(line) + 1 + wide(word) > w: out.append(line); line = word
        else: line = f'{line} {word}' if line else word
    return out + ([line] if line else [])
def fortune(text, w):
    """Words and who said them. Prose is refilled to fit; verse and dialogue keep their lines."""
    text = re.sub(r'.\x08', '', text); text = re.sub(r'\x1b\[[\d;?]*[A-Za-z]', '', text).expandtabs(4)
    text = ''.join(c for c in text if c == '\n' or c.isprintable()).strip('\n'); lines = [l.rstrip() for l in text.split('\n')]; by = ''
    for i in range(len(lines) - 1, 0, -1):
        if re.match(r'\s*--+\s*\S', lines[i]): by = re.sub(r'^\s*--+\s*', '', ' '.join(x.strip() for x in lines[i:])); lines = lines[:i]; break
    out, para = [], ''
    for k, l in enumerate(lines):
        long = k and len(lines[k-1]) > 52
        if para and l.strip() and long and not re.match(r'\s|[A-Z][\w ]{0,12}:\s', l): para += ' ' + l.strip()
        else:
            if para: out += wrap(para, w)
            para = l.strip()
            if not para and out and out[-1]: out.append('')
    out += wrap(para, w)
    while out and not out[-1]: out.pop()
    return out, wrap(by, w - 2)
# GNOME Terminal and its relatives draw octants themselves from 0.80 on; elsewhere they depend on the font, so stay with half-blocks
sharp = os.environ.get('VTE_VERSION', '0').isdigit() and int(os.environ.get('VTE_VERSION', '0')) >= 8000 and not os.environ.get('TERM_PROGRAM')
art = []
if cols >= 84:
    try: art = open(f'{HERE}/lotus/{look}{"" if sharp else "-plain"}.ans', encoding='utf-8').read().splitlines()
    except OSError: pass
gap = 44 + 5 if art else 2; w = max(20, min(64, cols - gap - 3))
name = ''
try:
    import pwd; p = pwd.getpwuid(os.getuid()); name = (p.pw_gecos.split(',')[0].split() or [p.pw_name])[0]; name = name[:1].upper() + name[1:]
except Exception: pass
words, by = fortune('' if sys.stdin.isatty() else sys.stdin.buffer.read(20000).decode('utf-8', 'replace'), w)
if len(words) > 16:         # an essay would push the lake off the screen: draw a shorter one
    try:
        import subprocess; s = subprocess.run(['fortune', '-s'], capture_output=True, timeout=1, env={**os.environ, 'PATH': os.environ.get('PATH', '') + ':/usr/games'}).stdout.decode('utf-8', 'replace')
        if s.strip(): words, by = fortune(s, w)
    except Exception: pass
right = [rgb(COPPER, f'{hello}, {name}' if name else hello, '1;'), rgb(DIM, time.strftime('%A, ', now) + str(now.tm_mday) + time.strftime(' %B  ·  %H:%M', now))]
if words:
    right += ['', rgb(COPPER, '───') + rgb(ROSE, '───') + rgb(JADE, '───'), ''] + [rgb(CREAM, x, '3;') if x else '' for x in words]
    if by: right += [''] + [(rgb(JADE, '— ') if i == 0 else '  ') + rgb(ROSE, x) for i, x in enumerate(by)]
top = max(0, (len(art) - len(right)) // 2); n = max(len(art), len(right) + top); print()
for i in range(n):
    a = art[i] if i < len(art) else ' ' * 44; r = right[i - top] if 0 <= i - top < len(right) else ''
    print(('  ' + a + '   ' if art else '  ') + r)
