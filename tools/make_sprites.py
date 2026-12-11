"""Fadıl'ın pixel art karelerini üretir: python tools/make_sprites.py
Her kare 32x24 piksel, sağa bakar; sola bakan kopyalar otomatik aynalanır."""
import os
from PIL import Image, ImageOps

W, H = 32, 24
PAL = {
    '.': (0, 0, 0, 0),
    'K': (10, 8, 7, 255),       # kontur
    'D': (20, 16, 13, 255),     # siyaha yakın tekir çizgisi
    'M': (44, 35, 28, 255),     # ana renk: çok koyu kahve
    'L': (70, 56, 42, 255),     # bacak/göğüs: koyu gri-kahve
    'T': (128, 96, 60, 255),    # ağız çevresi / kulak içi (sıcak kahve)
    'P': (168, 108, 94, 255),   # burun
    'E': (176, 166, 72, 255),   # göz
    'W': (235, 230, 215, 255),  # diş
    'Z': (90, 120, 210, 255),   # uyku z'leri
    'R': (226, 72, 96, 255),    # kalp
    'w': (250, 248, 242, 255),  # balon içi
    'a': (64, 22, 30, 255),     # minder kontur
    'b': (112, 38, 48, 255),    # minder koyu
    'c': (150, 56, 66, 255),    # minder
    'd': (186, 92, 98, 255),    # minder parlak
}

def blank():
    return [['.'] * W for _ in range(H)]

def stamp(g, rows, ox=0, oy=0):
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != '.' and 0 <= x + ox < W and 0 <= y + oy < H:
                g[y + oy][x + ox] = c
    return g

def setpx(g, x, y, s):
    for i, c in enumerate(s):
        g[y][x + i] = c

def to_img(g):
    im = Image.new('RGBA', (W, H))
    for y in range(H):
        for x in range(W):
            im.putpixel((x, y), PAL[g[y][x]])
    return im

def rows(s):
    return s.strip('\n').split('\n')

# ---------- ayakta gövde (bacaksız), satır 3..20 ----------
BODY = rows("""
....................K.....K.....
...................KTK...KTK....
...................KTMKKKMTK....
..KK..............KMMDMDMDMMK...
.KMDK.............KMMMDMDMMMMK..
KMMMDK...........KMMMMMMMMMMMK..
KDMMMK...........KMMMMMMMKEMMMK.
.KMDMK...........KMLMMMMMEEMMMK.
.KMMDK...........KLMMMMMMMMMMPK.
..KMMK..KKKKKKKKKKLLMMMMMMLLLLK.
..KDMK.KMMDMMMDMMMDKLLLMLTTTTK..
..KMMMKMMDMMMDMMMDMMKLLLTTTKK...
...KMMMMDMMMDMMMDMMMMKKKKKK.....
....KMMDMMMDMMMDMMMDMMLK........
....KMMDMMMDMMMDMMMDMMLLK.......
....KMMMMMMMMMMMMMMMMMLLK.......
.....KMMMMMMMMMMMMMMMMMK........
""")
BODY_TOP = 3  # gövde 3. satırdan başlar, bacaklar 20-23

TAIL_ALT = rows("""
.KK...
KMDK..
KMMDK.
KDMMK.
.KMDMK
.KMMDK
""")

def leg(g, x, off, near, top=20):
    """4 piksel genişliğinde bacak; off: ayağın üst kısma göre kayması."""
    inner = ['ML', 'LM', 'ML'] if near else ['MD', 'MM', 'MD']
    for i in range(3):
        dx = x + round(off * i / 3)
        setpx(g, dx, top + i, 'K' + inner[i] + 'K')
    setpx(g, x + off, top + 3, 'KKKK')

def standing(offs=(0, 0, 0, 0), blink=False, tail_alt=False, bob=0):
    g = blank()
    # uzak bacaklar önce, yakın bacaklar sonra
    leg(g, 5, offs[0], False)
    leg(g, 16, offs[2], False)
    stamp(g, BODY, 0, BODY_TOP + bob)
    leg(g, 10, offs[1], True)
    leg(g, 21, offs[3], True)
    if tail_alt:
        for y in range(6):
            setpx(g, 0, BODY_TOP + 3 + y + bob, '......')
        stamp(g, TAIL_ALT, 1, BODY_TOP + 2 + bob)
    if blink:
        setpx(g, 25, BODY_TOP + 6 + bob, 'MM')
        setpx(g, 25, BODY_TOP + 7 + bob, 'KK')
    return g

SIT = rows("""
................................
..................K.....K.......
.................KTK...KTK......
.................KTMKKKMTK......
................KMMDMDMDMMK.....
................KMMMDMDMMMMK....
...............KMMMMMMMMMMMK....
...............KMMMMMMMKEMMMK...
...............KMLMMMMMEEMMMK...
...............KLMMMMMMMMMMPK...
...........KKKKKLLMMMMMMLLLLK...
..........KMMDMKLLLMLLTTTTTK....
.........KMMDMMMKLLLLTTTKKK.....
........KMMDMMDMMKKLLLLK........
........KMDMMDMMMMKLLLLK........
.......KMMDMMDMMMMMKLLLK........
.......KMDMMDMMMMMMKLMLK........
.......KMMDMMDMMMMMKLMLK........
.......KMMMMMMMMMMMKLMLK........
.......KMMMMMMMMMMKKLMLK........
..KKK..KMMMMMMMMMMKKLMLK........
.KMDMKKKMMMMMMMMMKKKLMLK........
KMDMDMMMMDMDMDMKKTTKTTK.........
.KKKKKKKKKKKKKKKKKKKKKK.........
""")

def sitting(blink=False, wag=False, yawn=0, meow=False):
    g = [list(r.ljust(W, '.')) for r in SIT]
    if wag:
        setpx(g, 0, 19, '.KK....')
        setpx(g, 0, 20, 'KMDKK..')
        setpx(g, 0, 21, 'KDMDMKK')
        setpx(g, 0, 22, '.KMDMMM')
    if blink or yawn:
        setpx(g, 24, 7, 'MM')
        setpx(g, 23, 8, 'MKK')
    if meow:
        setpx(g, 22, 10, 'LLLLKK')
        setpx(g, 22, 11, 'LLKPPK')
        setpx(g, 22, 12, 'TKKKK.')
    if yawn == 1:
        setpx(g, 22, 10, 'LLLLKK')
        setpx(g, 22, 11, 'LLKPPK')
        setpx(g, 22, 12, 'TKKKK.')
    if yawn == 2:
        setpx(g, 22, 9, 'MMMMMPK')
        setpx(g, 22, 10, 'LLLKWWK')
        setpx(g, 21, 11, 'LLLKPPPK')
        setpx(g, 21, 12, 'LLLKPPWK')
        setpx(g, 22, 13, 'LLKKKK.')
    return g

LOAF = rows("""
....................K....K......
...................KTK..KTK.....
..........KKKKKKKKKKTMKKMTK.....
........KKMMDMMDMMDKMMDMDMMK....
.......KMMDMMDMMDMMKMMMMMMMMK...
......KMMDMMDMMDMMDKMKKMMMMMK...
.....KMMMMMMMMMMMMMKLMMMMMMPK...
.....KMMMMMMMMMMMMMMKLLLTTTK....
..KKKMMMMMMMMMMMMMMMMKKLLLLK....
.KMDMDMDMMMMMMMMMMMMMMMKTTTK....
..KKKKKKKKKKKKKKKKKKKKKKKKK.....
""")

ZS = {1: rows("ZZZ\n.Z.\nZZZ"), 2: rows("ZZZ\n..Z\n.Z.\nZ..\nZZZ")}

def sleeping(breath=False, z=1):
    g = blank()
    stamp(g, LOAF, 0, 13)
    if breath:  # sırt 1 piksel kabarır
        for x in range(8, 19):
            col = [g[y][x] for y in range(14, 20)]
            for i, c in enumerate(col):
                g[13 + i][x] = c
        setpx(g, 7, 15, 'K')
    if z == 1:
        stamp(g, ZS[2], 27, 8)
    else:
        stamp(g, ZS[2], 29, 3)
    return g

STRETCH = rows("""
................................
................................
................................
................................
................................
..KK............................
.KMDK...........................
KMMDK...........................
KDMMK...........................
.KMDKKKKKKK.....................
..KMMMDMMDMKK...................
..KMMDMMDMMMMKK.....K.....K.....
...KMMMDMMDMMMMKK..KTK...KTK....
...KMMMMMMMMMMMMMKKKTMKKKMTK....
...KMMMMMMMMMMMMMMMKMMDMDMDMMK..
....KMDKMMMMMMMMMMMKMMMMMMMMMMK.
....KMMKKMLKMMMMMMMKMKKMMMMMMMK.
....KMDK.KMLKKMMMMMKLMMMMMMMMPK.
....KMMK.KLMK.KMMMMMKLLLTTTTTK..
....KMDK.KMLK..KKMMMMKKKKKKKK...
....KMMK.KLMK...KMLLLLLLLLLLLLK.
....KMDK.KMLK...KLMLMLMLMLMLMLLK
....KTTK.KTTK....KKKKKKKKKKKKKK.
................................
""")

def stretching(blink=True):
    g = [list(r.ljust(W, '.')[:W]) for r in STRETCH]
    # gözler kapalı, keyifli
    setpx(g, 22, 16, 'KK')
    return g

def crouch():
    g = blank()
    stamp(g, BODY, 0, BODY_TOP + 2)
    for x, near in ((5, False), (16, False), (10, True), (21, True)):
        setpx(g, x, 22, 'KMLK' if near else 'KMDK')
        setpx(g, x, 23, 'KKKK')
    return g

BUBBLE = rows("""
.KKKKKKKKKK.
KwwwwwwwwwwK
KwwRRwRRwwwK
KwRRRRRRRwwK
KwRRRRRRRwwK
KwwRRRRRwwwK
KwwwRRRwwwwK
KwwwwRwwwwwK
.KKKKKwKKKK.
.....KwK....
......K.....
""")

def cushion(w=42, h=15):
    im = Image.new('RGBA', (w, h))
    cx, cy, rx, ry = w / 2, h / 2, w / 2, h / 2 - 0.2
    def inside(x, y):
        return abs((x + .5 - cx) / rx) ** 3 + abs((y + .5 - cy) / ry) ** 2.4 <= 1
    for y in range(h):
        for x in range(w):
            if not inside(x, y):
                continue
            edge = not all(inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge:
                c = 'a'
            elif y <= 4:
                c = 'd'
            elif y >= h - 4:
                c = 'b'
            else:
                c = 'c'
            im.putpixel((x, y), PAL[c])
    # ortadaki düğme ve dikiş çizgisi
    for x in range(8, w - 8):
        if x % 3 == 0:
            im.putpixel((x, 8), PAL['b'])
    for dx in (-1, 0):
        im.putpixel((w // 2 + dx, 7), PAL['a'])
    return im

FRAMES = {}
# yürüyüş: çapraz bacak çiftleri birlikte hareket eder
FRAMES['walk'] = [
    standing((0, 0, 0, 0)),
    standing((-2, 2, 2, -2)),
    standing((0, 0, 0, 0)),
    standing((2, -2, -2, 2)),
]
FRAMES['idle'] = [standing(), standing(blink=True)]
FRAMES['sit'] = [sitting(), sitting(wag=True), sitting(blink=True)]
FRAMES['yawn'] = [sitting(blink=True), sitting(yawn=1), sitting(yawn=2), sitting(yawn=2), sitting(yawn=1)]
FRAMES['sleep'] = [sleeping(False, 1), sleeping(True, 2)]
FRAMES['stretch'] = [stretching()]
FRAMES['crouch'] = [crouch()]
FRAMES['air'] = [standing((-3, -2, 3, 2))]
FRAMES['meow'] = [sitting(), sitting(meow=True)]
FRAMES['purr'] = [sitting(blink=True), sitting(blink=True, wag=True)]
FRAMES['drag'] = [standing((-2, 2, 2, -2)), standing((2, -2, -2, 2))]

def main(out='assets', preview='preview'):
    os.makedirs(out, exist_ok=True)
    sheet_rows = []
    for name, frames in FRAMES.items():
        imgs = [to_img(f) for f in frames]
        for i, im in enumerate(imgs):
            im.save(os.path.join(out, f'{name}_{i}_r.png'))
            ImageOps.mirror(im).save(os.path.join(out, f'{name}_{i}_l.png'))
        sheet_rows.append(imgs)
    b = Image.new('RGBA', (12, 11))
    for y, r in enumerate(BUBBLE):
        for x, c in enumerate(r):
            b.putpixel((x, y), PAL[c])
    b.save(os.path.join(out, 'bubble_r.png'))
    ImageOps.mirror(b).save(os.path.join(out, 'bubble_l.png'))
    cushion().save(os.path.join(out, 'cushion.png'))
    if preview:
        cols = max(len(r) for r in sheet_rows)
        sheet = Image.new('RGBA', (cols * (W + 2), len(sheet_rows) * (H + 2)), (225, 230, 236, 255))
        for y, r in enumerate(sheet_rows):
            for x, im in enumerate(r):
                sheet.alpha_composite(im, (x * (W + 2), y * (H + 2)))
        sheet.alpha_composite(b, ((W + 2) * 2, (H + 2) * 4 + 2))
        sheet.alpha_composite(cushion(), ((W + 2) * 3, (H + 2) * 4 + 12))
        sheet.resize((sheet.width * 8, sheet.height * 8), Image.NEAREST).save(f'{preview}.png')

if __name__ == '__main__':
    main()
