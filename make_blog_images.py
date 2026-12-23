#!/usr/bin/env python3
"""Makes a 1200x630 cover for every blog post: assets/blog/<folder>-<lang>.png

The cover is the post's link preview (og:image), its image in the structured
data and the picture at the top of the post. build.py uses a cover if one is
there; posts without one fall back to the app icon.

Run after adding or retitling posts:  python3 make_blog_images.py
Covers are made only for languages the bundled font can draw (Latin, Cyrillic,
Greek); other languages keep the app icon.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blog  # noqa: E402

W, H, S = 1200, 630, 2
INK, PARCH, MUTED, BLUE = (29, 29, 31), (245, 245, 247), (110, 110, 115), (0, 102, 204)
BOLD = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
REG = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"


def drawable(text):
    return all(ord(c) < 0x530 or 0x1E00 <= ord(c) <= 0x1FFF or 0x2000 <= ord(c) <= 0x206F for c in text)


def wrap(d, text, font, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if d.textlength(trial, font=font) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return [l for l in lines if l]


def icon(path, size):
    im = Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), int(size * 4 * 0.225), fill=255)
    im.putalpha(m.resize((size, size), Image.LANCZOS))
    return im


def cover(name, app_icon, section, title, out):
    im = Image.new("RGB", (W * S, H * S), PARCH)
    d = ImageDraw.Draw(im)
    ic = icon(app_icon, 88 * S)
    im.paste(ic, (90 * S, 80 * S), ic)
    d.text((200 * S, 104 * S), name, font=ImageFont.truetype(BOLD, 34 * S), fill=INK)
    y = 230 * S
    if section:
        d.text((90 * S, y), section, font=ImageFont.truetype(REG, 30 * S), fill=BLUE)
        y += 58 * S
    for size in (64, 56, 50, 44):
        f = ImageFont.truetype(BOLD, size * S)
        lines = wrap(d, title, f, (W - 180) * S)
        if len(lines) * size * 1.18 <= (H - 70) - y / S:
            break
    for line in lines:
        d.text((90 * S, y), line, font=f, fill=INK)
        y += int(size * 1.18 * S)
    d.rectangle((0, (H - 12) * S, W * S, H * S), fill=BLUE)
    im.resize((W, H), Image.LANCZOS).save(out, optimize=True)


def main():
    site = json.load(open("site.json", encoding="utf-8"))
    os.makedirs("assets/blog", exist_ok=True)
    made = 0
    for folder in sorted(os.listdir(blog.POSTS)):
        d = os.path.join(blog.POSTS, folder)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".md"):
                continue
            lang = fn[:-3]
            post = blog.front(os.path.join(d, fn))
            if not drawable(post["title"] + post["section"] + site["app_name"]):
                continue
            cover(site["app_name"], "assets/app-icon-256.png", post["section"], post["title"],
                  f"assets/blog/{folder}-{lang}.png")
            made += 1
    print(f"made {made} covers in assets/blog/")


if __name__ == "__main__":
    main()
