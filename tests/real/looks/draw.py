"""A picture of a tmux screen: draw.py CAPTURE PNG [COLUMNS]. CAPTURE is what "tmux capture-pane -e -p -N" wrote. Needs Pillow (apk add py3-pillow)."""
import re, sys, os
from PIL import Image, ImageDraw, ImageFont
text = open(sys.argv[1]).read().rstrip('\n').split('\n')
F = next(f for f in ('/system/fonts/DroidSansMono.ttf', '/usr/share/fonts/dejavu/DejaVuSansMono.ttf') if os.path.exists(f)); font = ImageFont.truetype(F, 21)
fall = [ImageFont.truetype('/system/fonts/' + f, 20) for f in os.listdir('/system/fonts') if re.match('NotoSansSymbols', f)] if os.path.isdir('/system/fonts') else []
W, H = 13, 26; base = [(0,0,0),(205,0,0),(0,205,0),(205,205,0),(100,149,237),(205,0,205),(0,205,205),(229,229,229),(127,127,127),(255,0,0),(0,255,0),(255,255,0),(92,92,255),(255,0,255),(0,255,255),(255,255,255)]
def color(n): return base[n] if n < 16 else tuple(0 if v == 0 else 55 + 40 * v for v in ((n - 16) // 36, (n - 16) // 6 % 6, (n - 16) % 6)) if n < 232 else (8 + 10 * (n - 232),) * 3
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 56
im = Image.new('RGB', (cols * W, len(text) * H), (0, 0, 0)); d = ImageDraw.Draw(im)
fg, bg, bold, dim = (229,) * 3, None, 0, 0
for y, line in enumerate(text):
    x = 0
    for m in re.finditer(r'\033\[([0-9;:]*)m|\033\][^\033]*\033\\|(.)', line):
        if m[1] is not None:
            a = [int(v or 0) for v in re.split('[;:]', m[1] or '0')]
            while a:
                v = a.pop(0)
                if v == 0: fg, bg, bold, dim = (229,) * 3, None, 0, 0
                elif v == 1: bold = 1
                elif v == 2: dim = 1
                elif v in (38, 48) and a[:1] == [5]:
                    if v == 38: fg = color(a[1])
                    else: bg = color(a[1])
                    a = a[2:]
                elif 30 <= v < 38: fg = base[v - 30]
                elif 40 <= v < 48: bg = base[v - 40]
                elif 90 <= v < 98: fg = base[v - 82]
                elif v == 39: fg = (229,) * 3
                elif v == 49: bg = None
                elif v == 22: bold = dim = 0
            continue
        c = m[2]
        if not c: continue
        if bg: d.rectangle([x * W, y * H, x * W + W - 1, y * H + H - 1], fill=bg)
        ink = tuple(int(v * .55) for v in fg) if dim else fg
        use = font
        if c in '─': d.line([x * W, y * H + H // 2, x * W + W, y * H + H // 2], fill=ink, width=2)
        else:
            d.text((x * W, y * H), c, font=use, fill=ink)
            if bold: d.text((x * W + 1, y * H), c, font=use, fill=ink)
        x += 1
im.save(sys.argv[2]); print(im.size)
