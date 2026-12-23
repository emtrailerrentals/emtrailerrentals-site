#!/usr/bin/env python3
"""Build the branded blog card images from data/blog_posts.json.

Each post gets images/blog/<slug>.jpg (1200x630, also used as a share image)
and images/blog/<slug>-640.jpg (smaller copy for the blog page cards).
Add a new post to data/blog_posts.json and run:  python3 scripts/build_blog_images.py
"""
import json, os
from PIL import Image, ImageDraw, ImageOps, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY = (26, 47, 74); NAVY_D = (15, 30, 48); GOLD = (232, 185, 35)
LOGO_BG = (200, 216, 224); LINE = (38, 63, 94)
W, H = 1200, 630

def background():
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(NAVY_D[k] * (1 - t) + NAVY[k] * t) for k in range(3)))
    peaks = [(0, 560), (150, 450), (230, 500), (400, 300), (500, 400), (640, 230), (760, 380), (880, 320), (1040, 470), (1200, 400)]
    d.line(peaks, fill=LINE, width=6, joint='curve')
    d.line([(x, y + 34) for x, y in peaks], fill=(31, 54, 82), width=3, joint='curve')
    return im

def rounded_mask(size, r):
    m = Image.new('L', size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255); return m

def logo_badge(width):
    lg = Image.open(os.path.join(ROOT, 'images/logo.jpeg')).convert('RGB')
    pad, ring = 14, 7
    lw = width - 2 * (pad + ring); lh = round(lg.height * lw / lg.width)
    lg = lg.resize((lw, lh), Image.LANCZOS)
    bw, bh = width, lh + 2 * (pad + ring)
    badge = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    badge.paste(Image.new('RGB', (bw, bh), GOLD), (0, 0), rounded_mask((bw, bh), 26))
    inner = (bw - 2 * ring, bh - 2 * ring)
    badge.paste(Image.new('RGB', inner, LOGO_BG), (ring, ring), rounded_mask(inner, 20))
    badge.paste(lg, (ring + pad, ring + pad))
    return badge

def shadow(im, box, blur=14, alpha=150, off=(10, 14)):
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).rectangle((box[0] + off[0], box[1] + off[1], box[2] + off[0], box[3] + off[1]), fill=alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    im.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), sh)

def place_photo(im, name, box, frame_dx):
    d = ImageDraw.Draw(im); x0, y0, x1, y1 = box
    d.rectangle((x0 + frame_dx, y0 + 20, x1 + frame_dx, y1 + 20), outline=GOLD, width=6)
    shadow(im, box)
    ph = ImageOps.fit(Image.open(os.path.join(ROOT, 'images', name)).convert('RGB'), (x1 - x0, y1 - y0), Image.LANCZOS, centering=(0.5, 0.55))
    im.paste(ph, (x0, y0)); d.rectangle((x0, y0, x1, y1), outline=(255, 255, 255), width=6)

def build(post, variant):
    im = background()
    if post['photo'] == 'COLLAGE':
        boxes = [(330, 40, 1160, 360), (330, 380, 735, 590), (755, 380, 1160, 590)]
        for b, n in zip(boxes, ['enclosed-side.jpg', 'Utility-trailer1.jpg', 'hero-dump.jpg']):
            shadow(im, b, blur=10, alpha=130, off=(8, 10))
            ph = ImageOps.fit(Image.open(os.path.join(ROOT, 'images', n)).convert('RGB'), (b[2] - b[0], b[3] - b[1]), Image.LANCZOS)
            im.paste(ph, b[:2]); ImageDraw.Draw(im).rectangle(b, outline=(255, 255, 255), width=5)
        badge = logo_badge(250); im.paste(badge, (50, H - badge.height - 40), badge)
    elif variant == 0:   # photo right, badge bottom-left
        place_photo(im, post['photo'], (330, 40, 1150, 560), 22)
        badge = logo_badge(270); im.paste(badge, (40, H - badge.height - 36), badge)
    else:                # photo left, badge top-right
        place_photo(im, post['photo'], (50, 70, 870, 590), -22)
        badge = logo_badge(270); im.paste(badge, (W - 270 - 40, 36), badge)
    return im

def main():
    posts = json.load(open(os.path.join(ROOT, 'data/blog_posts.json')))
    out = os.path.join(ROOT, 'images/blog'); os.makedirs(out, exist_ok=True)
    for i, p in enumerate(posts):
        im = build(p, i % 2)
        im.save(os.path.join(out, p['slug'] + '.jpg'), quality=80, optimize=True, progressive=True)
        im.resize((640, 336), Image.LANCZOS).save(os.path.join(out, p['slug'] + '-640.jpg'), quality=78, optimize=True, progressive=True)
    print(f'Built {len(posts)} images in images/blog/')

if __name__ == '__main__':
    main()
