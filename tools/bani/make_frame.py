#!/usr/bin/env python3
"""
Generator bingkai "Template per Bani" — Silaturrohim & Reuni Bani KH. Hisyam Basri.

Isi bingkai (1200x1800, kertas 4R):
  - kepala hijau: hadits silaturahim + judul acara
  - foto Mbah KH. Hisyam bin H. Basri & istri yang menurunkan bani tsb
    (Hj. Asiyah atau Hj. Mardliyah, sesuai silsilah)
  - foto keluarga bani + nama bani
  - 3 kotak foto photobooth (1 besar, 2 kecil) yang dibuat transparan
  - kaki: tanggal & tempat acara

Pakai:
  python3 tools/bani/make_frame.py            # buat semua bani yang fotonya sudah ada
  python3 tools/bani/make_frame.py ummahatun  # satu bani saja

Menambah bani: taruh foto keluarganya di tools/bani/assets/bani-<id>.jpg,
jalankan skrip, lalu salin entri template yang dicetak ke public/js/templates.js.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ASSETS = os.path.join(HERE, 'assets')
FONTS = os.path.join(HERE, 'fonts')
OUT_DIR = os.path.join(ROOT, 'public', 'frames')

# Istri KH. Hisyam. foto=None -> siluet (tidak ada foto).
ISTRI = {
    'asiyah': {'nama': 'Hj. Asiyah', 'foto': None},
    'mardliyah': {'nama': 'Hj. Mardliyah', 'foto': 'sesepuh-mardliyah.jpg'},
}

# Silsilah sesuai banner: putra-putri di kiri dari Hj. Asiyah, di kanan dari Hj. Mardliyah.
# Template dibuat untuk bani yang fotonya ada di assets/bani-<id>.jpg.
# foto_ket (opsional): keterangan nama di bawah foto keluarga bani, mis. 'KH. Mahfudz & Hj. Ummahatun'.
BANI = [
    {'id': 'badriyah', 'nama': 'Hj. Badriyah', 'ibu': 'asiyah'},
    {'id': 'ummahatun', 'nama': 'Hj. Ummahatun', 'ibu': 'asiyah'},
    {'id': 'siti-rohimah', 'nama': 'Hj. Siti Rohimah', 'ibu': 'asiyah'},
    {'id': 'masrukhah', 'nama': 'Hj. Masrukhah', 'ibu': 'asiyah'},
    {'id': 'masazah', 'nama': "Hj. Mas'azah", 'ibu': 'asiyah'},
    {'id': 'binti-budrin', 'nama': 'Hj. Binti Budrin', 'ibu': 'mardliyah'},
    {'id': 'fulanatin', 'nama': 'Hj. Fulanatin', 'ibu': 'mardliyah'},
    {'id': 'hilaluddin', 'nama': 'H. Hilaluddin', 'ibu': 'mardliyah'},
    {'id': 'siti-zahrotun', 'nama': 'Hj. Siti Zahrotun', 'ibu': 'mardliyah'},
]

ACARA = {
    'hadits': 'مَنْ أَحَبَّ أَنْ يُبْسَطَ لَهُ فِي رِزْقِهِ وَيُنْسَأَ لَهُ فِي أَثَرِهِ فَلْيَصِلْ رَحِمَهُ',
    'judul': 'SILATURROHIM & REUNI',
    'sub': 'KELUARGA BESAR BANI KH. HISYAM BASRI',
    'tanggal': "AHAD, 17 JANUARI 2027  •  9 SYA'BAN 1448 H",
    'tempat': "PP. Induk Mamba'ul Ulum Awang-Awang, Mojosari, Mojokerto",
}

W, H = 1200, 1800
GREEN = (14, 77, 46)
GREEN_D = (8, 50, 30)
GREEN_L = (30, 105, 66)
GOLD = (196, 154, 72)
GOLD_L = (234, 204, 128)
CREAM = (251, 245, 230)
CREAM_D = (239, 226, 196)
BROWN = (128, 88, 30)

SLOTS = [
    {'x': 60, 'y': 852, 'w': 1080, 'h': 460},
    {'x': 60, 'y': 1332, 'w': 530, 'h': 330},
    {'x': 610, 'y': 1332, 'w': 530, 'h': 330},
]
SLOT_R = 16


# ------------------------------------------------------------------ util
def font(name, size, weight=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def text_w(f, s, track=0):
    return f.getlength(s) + track * max(len(s) - 1, 0)


def draw_text(d, cx, y, s, f, fill, track=0):
    x = cx - text_w(f, s, track) / 2
    if not track:
        d.text((x, y), s, font=f, fill=fill)
        return
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch) + track


def fit_font(name, s, max_w, size, weight=None, track=0):
    while size > 10:
        f = font(name, size, weight)
        if text_w(f, s, track) <= max_w:
            return f
        size -= 1
    return font(name, size, weight)


def cover(img, w, h, focus_y=0.4):
    s = max(w / img.width, h / img.height)
    r = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    x = (r.width - w) // 2
    y = int((r.height - h) * focus_y)
    return r.crop((x, y, x + w, y + h))


def arch_poly(x0, y0, x1, y1, steps=48):
    """Bentuk lengkung (atas setengah lingkaran, bawah lurus)."""
    r = (x1 - x0) / 2
    cx, cy = x0 + r, y0 + r
    pts = [(x0, y1), (x0, cy)]
    for i in range(steps + 1):
        a = math.pi + math.pi * i / steps
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts += [(x1, cy), (x1, y1)]
    return pts


def arch_mask(w, h):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).polygon(arch_poly(0, 0, w - 1, h - 1), fill=255)
    return m


def rounded_mask(size, r):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def star(d, cx, cy, r, fill=None, outline=None, width=1, inner=0.62):
    pts = []
    for i in range(16):
        a = math.pi / 8 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline, width=width)


def shadow_layer(img, draw_fn, blur=10, alpha=90, off=(0, 6)):
    sh = Image.new('L', (W, H), 0)
    draw_fn(ImageDraw.Draw(sh), off, alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.paste(Image.new('RGB', (W, H), (60, 40, 10)), (0, 0), sh)


def diamond(d, cx, cy, r, fill):
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill)


def divider(d, cx, y, half, color=GOLD):
    d.line((cx - half, y, cx - 22, y), fill=color, width=2)
    d.line((cx + 22, y, cx + half, y), fill=color, width=2)
    diamond(d, cx, y, 8, color)
    for s in (-1, 1):
        d.ellipse((cx + s * 32 - 4, y - 4, cx + s * 32 + 4, y + 4), outline=color, width=2)
        diamond(d, cx + s * half, y, 5, color)


# ------------------------------------------------------------- bagian
def background():
    small = Image.new('RGB', (W // 4, H // 4))
    px = small.load()
    cx, cy = W / 8, H / 8 * 1.1
    rmax = math.hypot(cx, cy)
    for y in range(small.height):
        for x in range(small.width):
            t = min(1, math.hypot(x - cx, y - cy) / rmax) ** 1.5
            px[x, y] = tuple(int(CREAM[i] + (CREAM_D[i] - CREAM[i]) * t) for i in range(3))
    bg = small.resize((W, H), Image.BICUBIC)
    pat = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pat)
    step = 120
    for j, y in enumerate(range(-step, H + step, step)):
        off = step / 2 if j % 2 else 0
        for x in range(-step, W + step, step):
            star(pd, x + off, y, 44, outline=(200, 170, 110, 45), width=2)
    bg.paste(pat, (0, 0), pat)
    return bg


def header(img):
    """Panel hijau atas dengan tepi bawah melengkung."""
    top, base, dip = 22, 236, 34
    pts = [(22, top), (W - 22, top), (W - 22, base)]
    for i in range(61):
        t = i / 60
        x = (W - 22) - t * (W - 44)
        pts.append((x, base + dip * math.sin(math.pi * t)))
    shadow_layer(img, lambda d, o, a: d.polygon([(x + o[0], y + o[1]) for x, y in pts], fill=a), blur=10, alpha=80)
    d = ImageDraw.Draw(img)
    grad = Image.new('RGB', (W, base + dip + 2))
    gd = ImageDraw.Draw(grad)
    for y in range(grad.height):
        t = y / grad.height
        gd.line((0, y, W, y), fill=tuple(int(GREEN_L[i] + (GREEN_D[i] - GREEN_L[i]) * t) for i in range(3)))
    m = Image.new('L', grad.size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    img.paste(grad, (0, 0), m)
    pat = Image.new('RGBA', grad.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(pat)
    for j, y in enumerate(range(-40, grad.height + 80, 80)):
        for x in range(-40 + (40 if j % 2 else 0), W + 80, 80):
            star(pd, x, y, 28, outline=(234, 204, 128, 28), width=1)
    pat.putalpha(Image.composite(pat.getchannel('A'), Image.new('L', grad.size, 0), m))
    img.paste(pat, (0, 0), pat)
    d.line(pts[3:], fill=GOLD, width=5)
    d.line([(x, y - 9) for x, y in pts[3:]], fill=GOLD_L, width=1)

    f_ar = font('Amiri-Bold.ttf', 46)
    s = ACARA['hadits']
    aw = f_ar.getlength(s, direction='rtl', language='ar')
    if aw > 1000:
        f_ar = font('Amiri-Bold.ttf', int(46 * 1000 / aw))
        aw = f_ar.getlength(s, direction='rtl', language='ar')
    d.text(((W - aw) / 2, 34), s, font=f_ar, fill=GOLD_L, direction='rtl', language='ar')
    divider(d, W // 2, 122, 300, GOLD)
    f_j = fit_font('Cinzel.ttf', ACARA['judul'], 1000, 58, 800)
    draw_text(d, W // 2, 138, ACARA['judul'], f_j, CREAM)
    f_s = fit_font('Montserrat.ttf', ACARA['sub'], 980, 22, 700, track=5)
    draw_text(d, W // 2, 214, ACARA['sub'], f_s, GOLD_L, track=5)


def silhouette(w, h):
    """Siluet berhijab untuk sesepuh tanpa foto."""
    im = Image.new('RGB', (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            t = min(1, math.hypot((x - w / 2) / w, (y - h * 0.4) / h) * 1.6)
            px[x, y] = tuple(int(GREEN_L[i] + (GREEN_D[i] - GREEN_L[i]) * t) for i in range(3))
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = (234, 204, 128, 120)
    cx = w / 2
    d.ellipse((cx - w * 0.24, h * 0.18, cx + w * 0.24, h * 0.56), fill=col)
    d.chord((cx - w * 0.52, h * 0.5, cx + w * 0.52, h * 1.5), 180, 360, fill=col)
    d.polygon([(cx - w * 0.24, h * 0.40), (cx + w * 0.24, h * 0.40), (cx + w * 0.36, h * 0.66), (cx - w * 0.36, h * 0.66)], fill=col)
    d.ellipse((cx - w * 0.15, h * 0.26, cx + w * 0.15, h * 0.49), fill=(251, 245, 230, 70))
    im.paste(lay, (0, 0), lay)
    return im


def arch_portrait(img, x0, y0, w, h, photo):
    g, gr = 7, 3
    shadow_layer(img, lambda d, o, a: d.polygon([(x + o[0], y + o[1]) for x, y in arch_poly(x0 - 12, y0 - 12, x0 + w + 12, y0 + h + 12)], fill=a), blur=9, alpha=90)
    d = ImageDraw.Draw(img)
    d.polygon(arch_poly(x0 - g - gr, y0 - g - gr, x0 + w + g + gr, y0 + h + g + gr), fill=GREEN)
    d.polygon(arch_poly(x0 - g, y0 - g, x0 + w + g, y0 + h + g), fill=GOLD)
    d.polygon(arch_poly(x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2), fill=GOLD_L)
    img.paste(photo, (x0, y0), arch_mask(w, h))


def framed_box(d, box, r, gold_w=7, green_w=3):
    x0, y0, x1, y1 = box
    g = gold_w + green_w
    d.rounded_rectangle((x0 - g, y0 - g, x1 + g, y1 + g), r + g, fill=GREEN)
    d.rounded_rectangle((x0 - gold_w, y0 - gold_w, x1 + gold_w, y1 + gold_w), r + gold_w, fill=GOLD)
    d.rounded_rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), r + 2, fill=GOLD_L)


def make(bani):
    ibu = ISTRI[bani['ibu']]
    img = background()
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W - 1, H - 1), outline=GREEN, width=22)
    header(img)
    d = ImageDraw.Draw(img)
    d.rectangle((30, 30, W - 31, H - 31), outline=GOLD, width=3)

    # --- sesepuh (kiri) ---
    aw, ah, ay = 214, 290, 312
    ax1, ax2 = 66, 66 + aw + 76
    hisyam = cover(Image.open(os.path.join(ASSETS, 'sesepuh-hisyam.jpg')).convert('RGB'), aw, ah, 0.35)
    if ibu['foto']:
        istri = cover(Image.open(os.path.join(ASSETS, ibu['foto'])).convert('RGB'), aw, ah, 0.3)
    else:
        istri = silhouette(aw, ah)
    arch_portrait(img, ax1, ay, aw, ah, hisyam)
    arch_portrait(img, ax2, ay, aw, ah, istri)
    d = ImageDraw.Draw(img)
    mx, my = ax1 + aw + 38, ay + ah * 0.55
    d.ellipse((mx - 27, my - 27, mx + 27, my + 27), fill=GREEN, outline=GOLD, width=3)
    f_amp = font('CormorantGaramond-Italic.ttf', 46, 700)
    draw_text(d, mx, my - 30, '&', f_amp, GOLD_L)
    f_n = font('Cinzel.ttf', 25, 800)
    f_n2 = font('Montserrat.ttf', 15, 700)
    ny = ay + ah + 20
    draw_text(d, ax1 + aw / 2, ny, 'KH. HISYAM', f_n, GREEN)
    draw_text(d, ax1 + aw / 2, ny + 32, 'BIN H. BASRI', f_n2, BROWN, track=2)
    draw_text(d, ax2 + aw / 2, ny, ibu['nama'].upper(), fit_font('Cinzel.ttf', ibu['nama'].upper(), aw + 20, 25, 800), GREEN)
    draw_text(d, ax2 + aw / 2, ny + 32, 'ISTRI', f_n2, BROWN, track=2)

    vx = ax2 + aw + 30
    d.line((vx, ay + 10, vx, ny + 40), fill=GOLD, width=2)
    star(d, vx, (ay + ny + 50) / 2, 11, fill=GOLD)

    # --- foto keluarga bani (kanan) ---
    ph = Image.open(os.path.join(ASSETS, 'bani-%s.jpg' % bani['id'])).convert('RGB')
    bx0, bx1 = vx + 32, W - 66
    bw = bx1 - bx0
    ket = bani.get('foto_ket')
    bh = min(round(bw * ph.height / ph.width), (ny - 6 - ay) if ket else (ny + 50 - ay))
    by0 = ay
    box = (bx0, by0, bx1, by0 + bh)
    shadow_layer(img, lambda d2, o, a: d2.rounded_rectangle((box[0] - 10 + o[0], box[1] - 10 + o[1], box[2] + 10 + o[0], box[3] + 10 + o[1]), 26, fill=a), blur=10, alpha=90)
    d = ImageDraw.Draw(img)
    framed_box(d, box, 16)
    img.paste(cover(ph, bw, bh, 0.3), box[:2], rounded_mask((bw, bh), 16))
    if ket:
        draw_text(d, (bx0 + bx1) / 2, ny, ket.upper(), fit_font('Cinzel.ttf', ket.upper(), bw, 25, 800), GREEN)
        draw_text(d, (bx0 + bx1) / 2, ny + 32, 'BANI ' + bani['nama'].upper(), f_n2, BROWN, track=2)

    # --- nama bani ---
    ty = 702
    title = 'BANI ' + bani['nama'].upper()
    f_t = fit_font('Cinzel.ttf', title, 1060, 78, 900)
    draw_text(d, W // 2 + 3, ty + 3, title, f_t, (205, 172, 105))
    draw_text(d, W // 2, ty, title, f_t, GREEN)
    sub = 'Dzurriyah KH. Hisyam bin H. Basri & %s' % ibu['nama']
    f_sub = fit_font('CormorantGaramond-Italic.ttf', sub, 900, 32, 700)
    sy = ty + f_t.size + 12
    draw_text(d, W // 2, sy, sub, f_sub, BROWN)
    sw = text_w(f_sub, sub) / 2
    for s in (-1, 1):
        x = W // 2 + s * (sw + 26)
        d.line((x, sy + 22, x + s * 70, sy + 22), fill=GOLD, width=2)
        diamond(d, x + s * 76, sy + 22, 5, GOLD)

    # --- kotak foto photobooth ---
    for s in SLOTS:
        shadow_layer(img, lambda d2, o, a, s=s: d2.rounded_rectangle((s['x'] - 9 + o[0], s['y'] - 9 + o[1], s['x'] + s['w'] + 9 + o[0], s['y'] + s['h'] + 9 + o[1]), SLOT_R + 9, fill=a), blur=8, alpha=80)
    d = ImageDraw.Draw(img)
    for s in SLOTS:
        framed_box(d, (s['x'], s['y'], s['x'] + s['w'], s['y'] + s['h']), SLOT_R, gold_w=6, green_w=3)

    # --- kaki: tanggal & tempat ---
    f_tg = fit_font('Cinzel.ttf', ACARA['tanggal'], 900, 26, 800)
    pw = text_w(f_tg, ACARA['tanggal']) + 70
    py = SLOTS[1]['y'] + SLOTS[1]['h'] + 22
    pill = (W / 2 - pw / 2, py, W / 2 + pw / 2, py + 46)
    d.rounded_rectangle(pill, 23, fill=GREEN, outline=GOLD, width=3)
    draw_text(d, W // 2, py + 8, ACARA['tanggal'], f_tg, CREAM)
    f_tp = font('Montserrat.ttf', 17, 600)
    draw_text(d, W // 2, py + 54, ACARA['tempat'], f_tp, GREEN_D, track=1)

    # --- lubangi kotak foto ---
    out = img.convert('RGBA')
    alpha = Image.new('L', (W, H), 255)
    ad = ImageDraw.Draw(alpha)
    for s in SLOTS:
        ad.rounded_rectangle((s['x'], s['y'], s['x'] + s['w'] - 1, s['y'] + s['h'] - 1), SLOT_R, fill=0)
    out.putalpha(alpha)
    path = os.path.join(OUT_DIR, 'bani-%s.webp' % bani['id'])
    out.save(path, 'WEBP', quality=88, method=6)

    rects = ', '.join('{x:%d,y:%d,w:%d,h:%d}' % (s['x'], s['y'], s['w'], s['h']) for s in SLOTS)
    print("  { id: 'bani-%s', name: 'Bani %s', desc: 'Reuni Bani KH. Hisyam Basri, 3 foto', layout: 'overlay', slots: %d, defaultFilter: 'normal',\n"
          "    overlay: '/frames/bani-%s.webp', rects: [%s] }," % (bani['id'], bani['nama'].replace("'", "\\'"), len(SLOTS), bani['id'], rects))
    return path


if __name__ == '__main__':
    pilih = sys.argv[1:]
    for b in BANI:
        if pilih and b['id'] not in pilih:
            continue
        if not os.path.exists(os.path.join(ASSETS, 'bani-%s.jpg' % b['id'])):
            if pilih:
                print('!! foto belum ada: assets/bani-%s.jpg' % b['id'])
            continue
        print('->', make(b))
