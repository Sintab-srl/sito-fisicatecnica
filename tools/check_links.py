#!/usr/bin/env python3
"""Controlla che ogni href/src/url() locale di _site/ punti a un file esistente,
con la stessa regola di nginx (try_files $uri $uri.html $uri/index.html)."""
import re, sys
from pathlib import Path
from urllib.parse import urlsplit, unquote

SITE = Path(__file__).resolve().parent.parent / "_site"
ATTR = re.compile(r'(?:href|src|data-[a-z-]*src|poster)=["\']([^"\']+)["\']', re.I)
ANYATTR = re.compile(r'\b[a-z-]+=["\'](/wp-(?:content|includes)/[^"\'\s]+)["\']', re.I)  # data-bg, data-bg-url e simili
INLINE_URL = re.compile(r"url\(\s*[\"']?(/wp-[^)\"']+)", re.I)
SRCSET = re.compile(r'(?:data-)?srcset=["\']([^"\']+)["\']', re.I)

def exists(url_path):
    p = SITE / unquote(url_path).lstrip("/")
    return p.is_file() or p.with_name(p.name + ".html").is_file() or (p / "index.html").is_file()

missing = {}
for f in SITE.rglob("*.html"):
    t = f.read_text(encoding="utf-8")
    urls = ATTR.findall(t) + ANYATTR.findall(t) + INLINE_URL.findall(t)
    for s in SRCSET.findall(t):
        urls += [x.split()[0] for x in re.split(r",\s+", s) if x.strip()]
    for u in urls:
        if u.startswith(("#", "data:", "mailto:", "tel:", "javascript:", "http:", "https:", "//")):
            continue
        sp = urlsplit(u)
        path = sp.path if sp.path.startswith("/") else "/" + str((f.parent.relative_to(SITE) / sp.path)) if sp.path else ""
        if path and path != "/" and not exists(path):
            missing.setdefault(path, set()).add(str(f.relative_to(SITE)))
for p, fs in sorted(missing.items()):
    print(p, "<-", ", ".join(sorted(fs))[:80])
print(len(missing), "riferimenti mancanti")
