#!/usr/bin/env python3
"""Build the static website: python3 site/build.py [output directory]

Each file in site/pages is a "key: value" header, a "---" line and an HTML body.
Adding a file there is enough to publish it and list it in the sitemap.
"""

import html
import json
import shutil
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
BASE = "https://amirh3347.github.io/backupstic/"
REPO = "https://github.com/amirh3347/backupstic"
LABELS = {
    "en": {"guides": "Guides", "docs": "Setup", "home": "Home", "other": ("فارسی", "fa/", "fa")},
    "fa": {"guides": "راهنماها", "docs": "راه‌اندازی", "home": "خانه", "other": ("English", "", "en")},
}


def load(path):
    header, body = path.read_text(encoding="utf-8").split("\n---\n", 1)
    page = dict(line.split(": ", 1) for line in header.splitlines())
    slug = path.relative_to(SITE / "pages").with_suffix("").as_posix()
    page["path"] = "" if slug == "index" else slug.removesuffix("/index") + "/"
    page["body"] = body
    page.setdefault("lang", "en")
    return page


def structured_data(page, url):
    if page["path"] in ("", "fa/"):
        return {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": "Backupstic",
            "description": page["description"],
            "url": url,
            "inLanguage": page["lang"],
            "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Linux, Docker",
            "license": "https://opensource.org/license/mit",
            "image": BASE + "assets/social-preview.png",
            "sameAs": REPO,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Backupstic", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": page["title"], "item": url},
        ],
    }


def render(page):
    url = BASE + page["path"]
    root = "../" * page["path"].count("/")
    home = root or "./"
    labels = LABELS[page["lang"]]
    title, description = html.escape(page["title"]), html.escape(page["description"])
    alternates = ""
    if page["path"] in ("", "fa/"):
        alternates = "".join(
            f'<link rel="alternate" hreflang="{lang}" href="{BASE}{path}">\n'
            for lang, path in (("en", ""), ("fa", "fa/"), ("x-default", ""))
        )
    data = json.dumps(structured_data(page, url), ensure_ascii=False).replace("<", "\\u003c")
    other, other_path, other_lang = labels["other"]
    home_path = "fa/" if page["lang"] == "fa" else ""
    body = page["body"].replace("{root}", home if not root else root).replace("{repo}", REPO)
    if page["path"] not in ("", "fa/"):
        body = f'<article class="wrap article">\n{body}</article>\n'
    return f"""<!DOCTYPE html>
<html lang="{page['lang']}" dir="{'rtl' if page['lang'] == 'fa' else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{url}">
{alternates}<meta name="color-scheme" content="light dark">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Backupstic">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}assets/social-preview.png">
<meta property="og:image:width" content="1280">
<meta property="og:image:height" content="640">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/svg+xml" href="{root}assets/favicon.svg">
<link rel="stylesheet" href="{root}assets/style.css">
<script type="application/ld+json">{data}</script>
</head>
<body>
<header class="wrap top">
<a class="brand" href="{home}{home_path}"><img src="{root}assets/favicon.svg" width="30" height="30" alt="">Backupstic</a>
<nav>
<a href="{home}{home_path}#guides">{labels['guides']}</a>
<a href="{REPO}/blob/main/docs/SETUP.md">{labels['docs']}</a>
<a href="{home}{other_path}" lang="{other_lang}" hreflang="{other_lang}">{other}</a>
<a href="{REPO}">GitHub</a>
</nav>
</header>
<main>
{body}</main>
<footer class="wrap">
<p dir="ltr">Backupstic is free software under the <a href="{REPO}/blob/main/LICENSE">MIT License</a>. Independent project, not affiliated with restic.</p>
</footer>
</body>
</html>
"""


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"
    pages = [load(path) for path in sorted((SITE / "pages").rglob("*.html"))]
    shutil.copytree(SITE / "assets", out / "assets", dirs_exist_ok=True)
    shutil.copytree(ROOT / "docs/images", out / "assets/images", dirs_exist_ok=True)
    shutil.copy(ROOT / "frontend/static/favicon.svg", out / "assets/favicon.svg")
    for page in pages:
        target = out / page["path"] / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(page), encoding="utf-8")
    urls = "".join(f"  <url><loc>{BASE}{page['path']}</loc></url>\n" for page in pages)
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n',
        encoding="utf-8",
    )
    print(f"Built {len(pages)} pages in {out}")


if __name__ == "__main__":
    main()
