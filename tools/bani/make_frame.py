#!/usr/bin/env python3
"""
Generator bingkai "Template per Bani" — Reuni Bani KH. Hisyam Basri.

Isi bingkai (1200x1800, kertas 4R):
  - pita hadits silaturahim (dari banner reuni)
  - foto Mbah KH. Hisyam & para istri (dari banner reuni)
  - judul + foto keluarga bani yang dipilih
  - 3 kotak foto photobooth (1 besar, 2 kecil) yang dibuat transparan

Pakai:
  python3 tools/bani/make_frame.py            # buat semua bani di BANI
  python3 tools/bani/make_frame.py ummahatun  # satu bani saja

Menambah bani: taruh foto keluarganya di tools/bani/assets/bani-<id>.jpg lalu
tambahkan satu baris di BANI di bawah, jalankan skrip, dan salin entri template
yang dicetak ke public/js/templates.js.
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

# id: dipakai untuk nama file (public/frames/bani-<id>.webp) dan id template
# judul: tulisan besar nama bani
BANI = [
    {'id': 'ummahatun', 'judul': 'BANI HJ. UMMAHATUN'},
]

ACARA = {
    'atas': 'DZURRIYAH KH. HISYAM BIN H. BASRI',
    'baris1': 'SILATURROHIM',
    'baris2': '& REUNI',
    'keluarga': 'KELUARGA BESAR',
    'besar': 'BANI KH. HISYAM BASRI',
    'tanggal': 'AHAD, 17 JANUARI 2027',
    'hijriah': "9 SYA'BAN 1448 H",
    'tempat': ["PP. INDUK MAMBA'UL ULUM", 'AWANG-AWANG MOJOSARI MOJOKERTO'],
    'motto': '\u201cMerawat Tradisi Nasyrus Sanad dan Memperkuat Daya Saing Generasi Emas\u201d',
}

W, H = 1200, 1800
GREEN = (14, 77, 46)
GREEN_D = (9, 52, 31)
GOLD = (196, 154, 72)
GOLD_L = (232, 200, 120)
CREAM = (250, 243, 226)
CREAM_D = (238, 224, 192)
BROWN = (140, 98, 36)

# kotak foto photobooth (lubang transparan)
SLOTS = [
    {'x': 60, 'y': 1012, 'w': 1080, 'h': 400},
    {'x': 60, 'y': 1430, 'w': 530, 'h': 290},
    {'x': 610, 'y': 1430, 'w': 530, 'h': 290},
]
SLOT_R = 14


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
    """Tulis teks rata tengah di cx dengan jarak huruf `track`."""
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


def rounded_mask(size, r):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def star(d, cx, cy, r, fill=None, outline=None, width=1):
    pts = []
    for i in range(16):
        a = math.pi / 8 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.62
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline, width=width)


def background():
    # gradasi radial krem
    small = Image.new('RGB', (W // 4, H // 4))
    px = small.load()
    cx, cy = W / 8, H / 8
    rmax = math.hypot(cx, cy)
    for y in range(small.height):
        for x in range(small.width):
            t = min(1, math.hypot(x - cx, y - cy) / rmax) ** 1.6
            px[x, y] = tuple(int(CREAM[i] + (CREAM_D[i] - CREAM[i]) * t) for i in range(3))
    bg = small.resize((W, H), Image.BICUBIC)
    # pola bintang segi-8 tipis seperti banner
    pat = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pat)
    step = 110
    for j, y in enumerate(range(-step, H + step, step)):
        off = step / 2 if j % 2 else 0
        for x in range(-step, W + step, step):
            star(pd, x + off, y, 40, outline=(205, 178, 120, 60), width=2)
    bg.paste(pat, (0, 0), pat)
    return bg


def paste_feather(canvas, img, xy, feather):
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).rectangle((feather, feather, img.width - feather, img.height - feather), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(feather / 2))
    canvas.paste(img, xy, m)


def shadow(canvas, box, r, blur=10, alpha=90, off=(0, 6)):
    sh = Image.new('L', (W, H), 0)
    x0, y0, x1, y1 = box
    ImageDraw.Draw(sh).rounded_rectangle((x0 + off[0], y0 + off[1], x1 + off[0], y1 + off[1]), r, fill=alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas.paste(Image.new('RGB', (W, H), (60, 40, 10)), (0, 0), sh)


def framed_box(d, box, r, gold_w=7, green_w=3):
    """Bingkai emas + garis hijau di sekeliling kotak (kotak di dalamnya belum diisi)."""
    x0, y0, x1, y1 = box
    g = gold_w + green_w
    d.rounded_rectangle((x0 - g, y0 - g, x1 + g, y1 + g), r + g, fill=GREEN)
    d.rounded_rectangle((x0 - gold_w, y0 - gold_w, x1 + gold_w, y1 + gold_w), r + gold_w, fill=GOLD)
    d.rounded_rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), r + 2, fill=GOLD_L)


def divider(d, cx, y, half):
    d.line((cx - half, y, cx - 18, y), fill=GOLD, width=2)
    d.line((cx + 18, y, cx + half, y), fill=GOLD, width=2)
    d.polygon([(cx, y - 8), (cx + 8, y), (cx, y + 8), (cx - 8, y)], fill=GOLD)
    for s in (-1, 1):
        d.ellipse((cx + s * 26 - 4, y - 4, cx + s * 26 + 4, y + 4), outline=GOLD, width=2)


def corner(d, x, y, sx, sy):
    """Ornamen sudut sederhana: dua garis siku + bintang kecil."""
    L = 80
    d.line((x, y, x + sx * L, y), fill=GOLD, width=3)
    d.line((x, y, x, y + sy * L), fill=GOLD, width=3)
    d.line((x + sx * 10, y + sy * 10, x + sx * (L - 20), y + sy * 10), fill=GOLD, width=1)
    d.line((x + sx * 10, y + sy * 10, x + sx * 10, y + sy * (L - 20)), fill=GOLD, width=1)
    star(d, x + sx * 26, y + sy * 26, 9, fill=GOLD)


def make(bani):
    img = background()
    d = ImageDraw.Draw(img)

    # bingkai luar
    d.rectangle((0, 0, W - 1, H - 1), outline=GREEN, width=22)
    d.rectangle((30, 30, W - 31, H - 31), outline=GOLD, width=3)
    for (x, y, sx, sy) in [(40, 40, 1, 1), (W - 41, 40, -1, 1)]:
        corner(d, x, y, sx, sy)

    # pita hadits
    had = Image.open(os.path.join(ASSETS, 'hadits.jpg')).convert('RGB')
    hw = 1040
    had = had.resize((hw, round(had.height * hw / had.width)), Image.LANCZOS)
    hx, hy = (W - hw) // 2, 52
    shadow(img, (hx, hy, hx + hw, hy + had.height), had.height // 2, blur=8, alpha=70, off=(0, 4))
    img.paste(had, (hx, hy), rounded_mask(had.size, had.height // 2))

    # sesepuh: Mbah KH. Hisyam & istri
    ses = Image.open(os.path.join(ASSETS, 'sesepuh.jpg')).convert('RGB')
    sw = 1110
    ses = ses.resize((sw, round(ses.height * sw / ses.width)), Image.LANCZOS)
    sy0 = hy + had.height + 6
    paste_feather(img, ses, ((W - sw) // 2, sy0), 16)
    y = sy0 + ses.height + 4

    d = ImageDraw.Draw(img)
    # judul bani
    f_atas = font('Montserrat.ttf', 19, 700)
    draw_text(d, W // 2, y, ACARA['atas'], f_atas, BROWN, track=4)
    y += 32
    divider(d, W // 2, y, 260)
    y += 12
    f_jud = fit_font('Cinzel.ttf', bani['judul'], 1040, 70, 800)
    draw_text(d, W // 2 + 2, y + 2, bani['judul'], f_jud, (190, 160, 95))
    draw_text(d, W // 2, y, bani['judul'], f_jud, GREEN)
    y += f_jud.size + 26

    # foto keluarga bani (kiri) + keterangan acara (kanan)
    ph = Image.open(os.path.join(ASSETS, 'bani-%s.jpg' % bani['id'])).convert('RGB')
    row_top, row_bot = y, SLOTS[0]['y'] - 32
    pbh = row_bot - row_top
    pbw = min(round(pbh * ph.width / ph.height), 560)
    pbh = round(pbw * ph.height / ph.width)
    px0 = 72
    py0 = row_top + (row_bot - row_top - pbh) // 2
    box = (px0, py0, px0 + pbw, py0 + pbh)
    shadow(img, (box[0] - 10, box[1] - 10, box[2] + 10, box[3] + 10), 26)
    d = ImageDraw.Draw(img)
    framed_box(d, box, 16)
    img.paste(ph.resize((pbw, pbh), Image.LANCZOS), box[:2], rounded_mask((pbw, pbh), 16))

    tcx = (box[2] + 12 + W - 50) // 2
    tmax = W - 60 - (box[2] + 30)
    ty = row_top + 4
    f_b1 = fit_font('Cinzel.ttf', ACARA['baris1'], tmax, 54, 800)
    draw_text(d, tcx, ty, ACARA['baris1'], f_b1, GREEN)
    ty += f_b1.size + 4
    draw_text(d, tcx, ty, ACARA['baris2'], f_b1, GREEN)
    ty += f_b1.size + 14
    f_kel = font('Montserrat.ttf', 21, 700)
    draw_text(d, tcx, ty, ACARA['keluarga'], f_kel, GREEN_D, track=5)
    ty += 34
    f_bes = fit_font('Cinzel.ttf', ACARA['besar'], tmax, 34, 800)
    draw_text(d, tcx, ty, ACARA['besar'], f_bes, GREEN)
    ty += f_bes.size + 20
    # pil tanggal
    f_tgl = fit_font('Cinzel.ttf', ACARA['tanggal'], tmax - 50, 30, 800)
    f_hij = font('Montserrat.ttf', 16, 700)
    pw = text_w(f_tgl, ACARA['tanggal']) + 56
    pill = (tcx - pw / 2, ty, tcx + pw / 2, ty + 86)
    shadow(img, tuple(int(v) for v in pill), 24, blur=6, alpha=70, off=(0, 4))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(pill, 24, fill=GREEN, outline=GOLD, width=3)
    draw_text(d, tcx, ty + 12, ACARA['tanggal'], f_tgl, CREAM)
    draw_text(d, tcx, ty + 54, ACARA['hijriah'], f_hij, GOLD_L, track=3)
    ty += 86 + 16
    f_tmp = font('Montserrat.ttf', 15, 700)
    for line in ACARA['tempat']:
        f_l = fit_font('Montserrat.ttf', line, tmax, 15, 700, track=1)
        draw_text(d, tcx, ty, line, f_l, GREEN_D, track=1)
        ty += 22

    # kotak foto photobooth
    for s in SLOTS:
        b = (s['x'], s['y'], s['x'] + s['w'], s['y'] + s['h'])
        shadow(img, (b[0] - 8, b[1] - 8, b[2] + 8, b[3] + 8), SLOT_R + 8, blur=8, alpha=80)
    d = ImageDraw.Draw(img)
    for s in SLOTS:
        framed_box(d, (s['x'], s['y'], s['x'] + s['w'], s['y'] + s['h']), SLOT_R, gold_w=6, green_w=3)

    # motto
    f_mot = fit_font('CormorantGaramond-Italic.ttf', ACARA['motto'], 1040, 27, 700)
    draw_text(d, W // 2, SLOTS[1]['y'] + SLOTS[1]['h'] + 14, ACARA['motto'], f_mot, GREEN_D)

    # lubangi kotak foto
    out = img.convert('RGBA')
    alpha = Image.new('L', (W, H), 255)
    ad = ImageDraw.Draw(alpha)
    for s in SLOTS:
        ad.rounded_rectangle((s['x'], s['y'], s['x'] + s['w'] - 1, s['y'] + s['h'] - 1), SLOT_R, fill=0)
    out.putalpha(alpha)

    path = os.path.join(OUT_DIR, 'bani-%s.webp' % bani['id'])
    out.save(path, 'WEBP', quality=88, method=6)
    rects = ', '.join('{x:%d,y:%d,w:%d,h:%d}' % (s['x'], s['y'], s['w'], s['h']) for s in SLOTS)
    nama = bani['judul'].title().replace('Hj.', 'Hj.').replace('H.', 'H.')
    print("  { id: 'bani-%s', name: '%s', desc: 'Reuni Bani KH. Hisyam Basri, 3 foto', layout: 'overlay', slots: %d, defaultFilter: 'normal',\n"
          "    overlay: '/frames/bani-%s.webp', rects: [%s] }," % (bani['id'], nama, len(SLOTS), bani['id'], rects))
    return path


if __name__ == '__main__':
    pilih = sys.argv[1:]
    for b in BANI:
        if not pilih or b['id'] in pilih:
            print('->', make(b))
