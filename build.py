#!/usr/bin/env python3
"""Build the http.kids static site.

    python build.py                 # fetch photos from Pexels, build into ./site
    python build.py --placeholders  # no network: draw grey placeholder photos

Output layout (served by GitHub Pages):
    site/index.html          grid of every code
    site/404/index.html      one page per code (http.kids/404)
    site/404.jpg             1200x630 card image (http.kids/404.jpg), used for og:image
    site/t/404.jpg           600x315 thumbnail for the grid
    site/404.html            GitHub Pages' real not-found page
    site/CNAME, robots.txt, sitemap.xml, style.css
"""
import argparse
import html
import io
import shutil
import sys
import time
import urllib.request
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).parent
DOMAIN = "http.kids"
BASE = f"https://{DOMAIN}"
W, H = 1200, 630
CACHE = ROOT / ".cache" / "photos"
OUT = ROOT / "site"

FONT_CANDIDATES = [
    ROOT / "fonts" / "font-bold.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    Path("/Library/Fonts/Arial Bold.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
]


def font(size):
    for p in FONT_CANDIDATES:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    sys.exit("No bold TrueType font found. Put one at fonts/font-bold.ttf.")


def fetch_photo(photo_id, placeholders):
    """Return the source photo as a PIL image (cached on disk)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{photo_id}.jpg"
    if not path.exists():
        if placeholders:
            img = Image.new("RGB", (1600, 1067), (150, 160, 170))
            ImageDraw.Draw(img).text((40, 40), f"pexels {photo_id}", fill="white", font=font(60))
            img.save(path, quality=80)
        else:
            url = (f"https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.jpeg"
                   "?auto=compress&cs=tinysrgb&w=1800")
            req = urllib.request.Request(url, headers={"User-Agent": "http.kids site builder"})
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(req, timeout=60) as r:
                        path.write_bytes(r.read())
                    break
                except Exception as e:  # noqa: BLE001
                    if attempt == 2:
                        sys.exit(f"Could not download Pexels photo {photo_id}: {e}")
                    time.sleep(2 * (attempt + 1))
    return Image.open(path).convert("RGB")


def crop_card(img, focus):
    """Scale and crop to exactly W x H, anchoring vertically at `focus`."""
    portrait = img.height > img.width
    if focus is None:
        focus = 0.3 if portrait else 0.5
    scale = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    x = (img.width - W) // 2
    y = round((img.height - H) * focus)
    return img.crop((x, y, x + W, y + H))


def draw_label(card, code, name):
    """Darken the bottom of the card and print the code and name on it."""
    band_h = 210
    shade = Image.new("L", (1, band_h))
    for i in range(band_h):
        shade.putpixel((0, i), int(200 * (i / band_h) ** 1.4))
    shade = shade.resize((W, band_h))
    black = Image.new("RGB", (W, band_h), (0, 0, 0))
    card.paste(black, (0, H - band_h), shade)

    d = ImageDraw.Draw(card)
    big, tag = font(118), font(30)
    code_txt = str(code)
    cw = d.textlength(code_txt, font=big)
    y = H - 150
    # shrink the name until it fits beside the number
    size = 46
    while d.textlength(name, font=font(size)) > W - 44 - cw - 28 - 36 and size > 24:
        size -= 2
    small = font(size)
    name_y = y + 54 + (46 - size) // 2
    tag_x = W - 44 - d.textlength(DOMAIN, font=tag)
    # soft shadow for legibility on busy photos
    shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((48, y + 4), code_txt, font=big, fill=(0, 0, 0, 160))
    sd.text((48 + cw + 32, name_y + 4), name, font=small, fill=(0, 0, 0, 160))
    sd.text((tag_x + 2, 32), DOMAIN, font=tag, fill=(0, 0, 0, 200))
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    card.paste(shadow, (0, 0), shadow)
    d.text((44, y), code_txt, font=big, fill=(255, 213, 79))   # sunny yellow
    d.text((44 + cw + 28, name_y), name, font=small, fill="white")
    d.text((tag_x, 30), DOMAIN, font=tag, fill="white")
    return card


def esc(s):
    return html.escape(str(s), quote=True)


def page_html(e, prev_e, next_e):
    code, name, caption = e["code"], e["name"], e["caption"]
    title = f"{code} {name}"
    url = f"{BASE}/{code}/"
    img = f"{BASE}/{code}.jpg"
    photo_page = f"https://www.pexels.com/photo/{e['photo']}/"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · http.kids</title>
<meta name="description" content="{esc(caption)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="http.kids">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(caption)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:secure_url" content="{img}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="{W}">
<meta property="og:image:height" content="{H}">
<meta property="og:image:alt" content="{esc(e.get('alt', title))}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(caption)}">
<meta name="twitter:image" content="{img}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header><a class="logo" href="/">http.kids</a></header>
<main class="code-page">
  <h1><span class="num">{code}</span> {esc(name)}</h1>
  <img class="card" src="/{code}.jpg" width="{W}" height="{H}" alt="{esc(e.get('alt', title))}">
  <p class="caption">{esc(caption)}</p>
  <nav class="pager">
    <a href="/{prev_e['code']}/">&larr; {prev_e['code']}</a>
    <a href="/">All codes</a>
    <a href="/{next_e['code']}/">{next_e['code']} &rarr;</a>
  </nav>
  <p class="credit">Photo from <a href="{photo_page}">Pexels</a>.
  Image link: <a href="/{code}.jpg">{DOMAIN}/{code}.jpg</a></p>
</main>
</body>
</html>
"""


def index_html(entries):
    groups = {"1": "1xx · Hang on", "2": "2xx · Nailed it", "3": "3xx · Go over there",
              "4": "4xx · Kid problems", "5": "5xx · Parent problems"}
    sections = []
    for prefix, label in groups.items():
        tiles = "\n".join(
            f'<a class="tile" href="/{e["code"]}/"><img loading="lazy" src="/t/{e["code"]}.jpg" '
            f'width="600" height="315" alt="{esc(e["code"])} {esc(e["name"])}: {esc(e.get("alt", ""))}">'
            f'<span>{esc(e["caption"])}</span></a>'
            for e in entries if str(e["code"]).startswith(prefix))
        sections.append(f'<h2>{esc(label)}</h2>\n<div class="grid">\n{tiles}\n</div>')
    desc = "HTTP status codes, explained by parenting. Paste http.kids/404 into Slack and see."
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>http.kids · HTTP status codes, explained by parenting</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{BASE}/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="http.kids">
<meta property="og:title" content="http.kids">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{BASE}/">
<meta property="og:image" content="{BASE}/200.jpg">
<meta property="og:image:width" content="{W}">
<meta property="og:image:height" content="{H}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{BASE}/200.jpg">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header><a class="logo" href="/">http.kids</a></header>
<main>
<p class="intro">HTTP status codes, explained by parenting. Use <code>http.kids/&lt;code&gt;</code>
for a page, or <code>http.kids/&lt;code&gt;.jpg</code> for just the picture.</p>
{chr(10).join(sections)}
<p class="credit">Photos from <a href="https://www.pexels.com/">Pexels</a>.</p>
</main>
</body>
</html>
"""


NOT_FOUND = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>404 Not Found · http.kids</title>
<meta property="og:title" content="404 Not Found">
<meta property="og:image" content="{BASE}/404.jpg">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header><a class="logo" href="/">http.kids</a></header>
<main class="code-page">
  <h1><span class="num">404</span> Not Found</h1>
  <img class="card" src="/404.jpg" width="{W}" height="{H}" alt="A giggling girl hiding under a blanket">
  <p class="caption">We looked everywhere. Even under the couch cushions.</p>
  <nav class="pager"><a href="/">See every code</a></nav>
</main>
</body>
</html>
"""

CSS = """:root{--bg:#fffaf0;--ink:#2b2a33;--accent:#ff7a59;--sun:#ffd54f;--muted:#6b6878}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 ui-rounded,"SF Pro Rounded",system-ui,-apple-system,"Segoe UI",sans-serif}
header{padding:18px 24px}
.logo{font-weight:800;font-size:22px;color:var(--ink);text-decoration:none}
.logo::before{content:"";display:inline-block;width:14px;height:14px;border-radius:50%;background:var(--accent);margin-right:8px;vertical-align:1px}
main{max-width:1100px;margin:0 auto;padding:0 20px 48px}
.intro{font-size:19px;max-width:720px}
code{background:#fff;border:1px solid #eee3cf;border-radius:6px;padding:1px 6px}
h2{margin:36px 0 12px;font-size:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}
.tile{display:block;background:#fff;border-radius:14px;overflow:hidden;color:var(--ink);text-decoration:none;box-shadow:0 1px 0 #eee3cf,0 6px 18px rgba(43,42,51,.06);transition:transform .15s}
.tile:hover{transform:translateY(-3px)}
.tile img{display:block;width:100%;height:auto}
.tile span{display:block;padding:10px 12px;font-size:15px}
.tile b{color:var(--accent)}
.code-page{max-width:900px;text-align:center}
.code-page h1{font-size:clamp(28px,5vw,44px);margin:8px 0 18px}
.num{color:var(--accent)}
.card{width:100%;height:auto;border-radius:18px;box-shadow:0 10px 30px rgba(43,42,51,.15)}
.caption{font-size:clamp(20px,3vw,26px);font-weight:600;margin:22px auto;max-width:700px}
.pager{display:flex;justify-content:center;gap:28px;margin:24px 0}
.pager a,.credit a{color:var(--accent)}
.credit{color:var(--muted);font-size:14px;margin-top:32px}
"""

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="30" fill="#ff7a59"/><circle cx="23" cy="27" r="4" fill="#fff"/><circle cx="41" cy="27" r="4" fill="#fff"/><path d="M20 40q12 10 24 0" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round"/></svg>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--placeholders", action="store_true", help="don't download; use grey placeholders")
    args = ap.parse_args()

    entries = yaml.safe_load((ROOT / "data" / "codes.yaml").read_text())
    entries.sort(key=lambda e: e["code"])
    codes = [e["code"] for e in entries]
    assert len(codes) == len(set(codes)), "duplicate code in codes.yaml"

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "t").mkdir(parents=True)

    for i, e in enumerate(entries):
        code = e["code"]
        card = crop_card(fetch_photo(e["photo"], args.placeholders), e.get("focus"))
        card = draw_label(card, code, e["name"])
        card.save(OUT / f"{code}.jpg", "JPEG", quality=84, progressive=True)
        card.resize((600, 315), Image.LANCZOS).save(OUT / "t" / f"{code}.jpg", "JPEG", quality=80)

        page_dir = OUT / str(code)
        page_dir.mkdir()
        prev_e, next_e = entries[i - 1], entries[(i + 1) % len(entries)]
        (page_dir / "index.html").write_text(page_html(e, prev_e, next_e))
        print(f"built {code}")

    (OUT / "index.html").write_text(index_html(entries))
    (OUT / "404.html").write_text(NOT_FOUND)
    (OUT / "style.css").write_text(CSS)
    (OUT / "favicon.svg").write_text(FAVICON)
    (OUT / "CNAME").write_text(DOMAIN + "\n")
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    urls = [f"{BASE}/"] + [f"{BASE}/{c}/" for c in codes]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    print(f"done: {len(entries)} codes -> {OUT}")


if __name__ == "__main__":
    main()
