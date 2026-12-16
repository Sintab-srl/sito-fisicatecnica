#!/usr/bin/env python3
"""Importa i contenuti di www.fisicatecnica.org (WordPress) nel sito Jekyll. Uso una tantum.
Serve: beautifulsoup4, lxml, markdownify, pyyaml. Legge _riferimento/ (api/ e mirror/, vedi README).

Scrive:
  _posts/                articoli in Markdown (modificabili dal CMS)
  _pagine-importate/     HTML ripulito delle pagine di testo (da rifinire e copiare a mano)
  _data/organigramma.yml presidente, vicepresidenti e consiglio
  _data/consigli-precedenti.yml
  wp-content/uploads/    immagini e PDF usati, con gli stessi percorsi del sito vecchio
  assets/fonts/ + assets/css/fonts.css  Cabin e Inter (sottoinsieme latin)
"""
import html, json, re, subprocess, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path

import yaml
from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

R = Path(__file__).resolve().parent.parent
RIF = R / "_riferimento"
HOST = re.compile(r"^https?://(www\.)?fisicatecnica\.org", re.I)
UA = {"User-Agent": "Mozilla/5.0 (migrazione sito)"}
MANCANTI = []


def scarica(url, dest):
    if dest.exists():
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(urllib.parse.quote(url, safe=":/?=&%"), headers=UA)
        dest.write_bytes(urllib.request.urlopen(req, timeout=120).read())
        return True
    except Exception as e:
        MANCANTI.append(f"{url} ({e})")
        return False


def locale(url):
    """URL del sito vecchio -> percorso locale. Scarica i file di wp-content/uploads."""
    if not url:
        return url
    url = html.unescape(url.strip())
    if url.startswith("//"):
        url = "https:" + url
    if not HOST.match(url):
        return url
    path = HOST.sub("", url) or "/"
    p = urllib.parse.unquote(path.split("?")[0].split("#")[0])
    if p.startswith("/wp-content/uploads/"):
        scarica("https://www.fisicatecnica.org" + p, R / p.lstrip("/"))
        return p
    return path


def riduci(path, lato=1600):
    """Riduce le immagini troppo grandi (lato lungo max 1600 px), sul posto."""
    f = R / path.lstrip("/")
    if f.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp") or not f.exists():
        return
    out = subprocess.run(["identify", "-format", "%w %h", str(f) + "[0]"], capture_output=True, text=True).stdout.split()
    if len(out) == 2 and max(map(int, out)) > lato:
        subprocess.run(["magick", str(f), "-resize", f"{lato}x{lato}>", "-quality", "85", str(f)], check=True)


# ---------- pulizia HTML comune ----------
TIENI = {"href", "src", "alt", "colspan", "rowspan", "title"}


def pulisci_html(node):
    for t in node(["script", "style", "noscript", "form", "link", "meta"]):
        t.decompose()
    # blocco file di WordPress: <object> anteprima PDF + pulsante "Scarica" -> solo il link
    for t in node.select(".wp-block-file"):
        a = t.find("a", href=True)
        if a:
            nuovo = node.new_tag("p") if hasattr(node, "new_tag") else BeautifulSoup("", "lxml").new_tag("p")
            link = BeautifulSoup(f'<a href="{a["href"]}">{a.get_text(strip=True) or "Scarica il documento"}</a>', "lxml").a
            nuovo.append(link)
            t.replace_with(nuovo)
        else:
            t.decompose()
    for t in node.select(".wp-block-buttons"):
        t.unwrap()
    for t in node.select(".wp-block-button"):
        a = t.find("a")
        if a:
            a["class"] = "btn"
        t.unwrap()
    for t in node.find_all(True):
        if t.name in ("span", "u") and not t.attrs.get("class") == ["btn"]:
            pass
        cls = t.get("class")
        attrs = {k: v for k, v in t.attrs.items() if k in TIENI}
        if t.name == "a" and cls == "btn":
            attrs["class"] = "btn"
        if t.name == "iframe":
            attrs = {k: v for k, v in t.attrs.items() if k in ("src", "title", "width", "height", "allow", "allowfullscreen")}
        t.attrs = attrs
        if t.name in ("a", "img", "iframe") and (t.get("href") or t.get("src")):
            k = "href" if t.name == "a" else "src"
            t[k] = locale(t[k])
        if t.name == "a" and t.get("href", "").startswith("http"):
            t["target"] = "_blank"
            t["rel"] = "noopener"
    for t in node.find_all("span"):
        t.unwrap()
    return node


# ---------- articoli ----------
class Conv(MarkdownConverter):
    def convert_iframe(self, el, text, parent_tags=None, **kw):
        return "\n\n" + str(el) + "\n\n"

    def convert_figcaption(self, el, text, parent_tags=None, **kw):
        return f"\n\n*{text.strip()}*\n\n" if text.strip() else ""

    def convert_table(self, el, text, parent_tags=None, **kw):
        return "\n\n" + str(el) + "\n\n"


def md(h):
    out = Conv(heading_style="ATX", bullets="-", strong_em_symbol="*", escape_underscores=False,
               escape_asterisks=False).convert(h)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    out = re.sub(r"[ \t]+\n", "\n", out)
    return out + "\n"


def q(s):
    return json.dumps(s, ensure_ascii=False)


def articoli():
    P = json.load(open(RIF / "api/posts-1.json")) + json.load(open(RIF / "api/posts-2.json"))
    C = {c["id"]: html.unescape(c["name"]) for c in json.load(open(RIF / "api/categories-1.json"))}
    M = {}
    for f in sorted((RIF / "api").glob("media-*.json")):
        for m in json.load(open(f)):
            M[m["id"]] = m
    redirect = []
    for p in P:
        slug = urllib.parse.unquote(p["slug"])
        file_slug = slug
        if not re.fullmatch(r"[a-z0-9-]+", slug):
            # titolo in caratteri "grassetto" Unicode: slug leggibile + 301 dal vecchio indirizzo
            file_slug = "diii4et-2026-phd-school" if "\U0001d5d7" in slug else re.sub(r"[^a-z0-9-]+", "-", slug).strip("-")
            redirect.append((p["link"].replace("https://www.fisicatecnica.org", ""), f"/{file_slug}/"))
        d = datetime.fromisoformat(p["date"])
        cats = [C[c] for c in p["categories"] if C.get(c) and c != 1]
        img = None
        m = M.get(p["featured_media"])
        if m:
            img = locale(m["source_url"])
            riduci(img)
        soup = BeautifulSoup(p["content"]["rendered"], "lxml")
        body = pulisci_html(soup.body or soup)
        for i in body.find_all("img"):
            riduci(i.get("src", ""))
        testo = md(body.decode_contents())
        titolo = html.unescape(BeautifulSoup(p["title"]["rendered"], "lxml").get_text()).strip()
        fm = [
            "---",
            f"title: {q(titolo)}",
            f"date: {d.strftime('%Y-%m-%d %H:%M:%S')}",  # ora come la mostrava WordPress (fuso del sito: Europe/Rome)
            f"categories: {q(cats)}",
        ]
        if img:
            fm.append(f"image: {q(img)}")
        fm.append("---")
        (R / "_posts" / f"{d:%Y-%m-%d}-{file_slug}.md").write_text("\n".join(fm) + "\n" + testo)
    print("articoli:", len(P))
    return redirect


# ---------- pagine di testo (Gutenberg) ----------
def pagine():
    out = R / "_pagine-importate"
    out.mkdir(exist_ok=True)
    Pg = {p["slug"]: p for p in json.load(open(RIF / "api/pages-1.json"))}
    for s in ["associazione", "chi-siamo", "statuto", "iscrizione", "macroaree-geografiche", "soci-onorari"]:
        soup = BeautifulSoup(Pg[s]["content"]["rendered"], "lxml")
        body = pulisci_html(soup.body)
        for i in body.find_all("img"):
            riduci(i.get("src", ""))
        h = re.sub(r"\n{3,}", "\n\n", body.decode_contents()).strip()
        (out / f"{s}.html").write_text(h + "\n")
    print("pagine:", len(Pg))


# ---------- organigramma ----------
def persona(w):
    img = w.find("img")
    cap = w.select_one("figcaption")
    a = cap.find("a") if cap else None
    nome = cap.find("b").get_text(strip=True) if cap and cap.find("b") else ""
    ruolo = ""
    if cap:
        br = cap.find("br")
        ruolo = " ".join(x.get_text(" ", strip=True) if hasattr(x, "get_text") else str(x).strip()
                         for x in (br.next_siblings if br else [])).strip()
    foto = locale(img["src"]) if img else None
    return {"nome": nome.title(), "ruolo": ruolo, "foto": foto, "link": html.unescape(a["href"]) if a else None}


def organigramma():
    s = BeautifulSoup(open(RIF / "mirror/organigramma.html").read(), "lxml")
    root = s.select_one("[data-elementor-type=wp-page]")
    gruppi, corrente = {"presidente": [], "vicepresidenti": [], "consiglio": []}, None
    for w in root.select("[data-widget_type]"):
        t = w["data-widget_type"]
        if t == "text-editor.default":
            txt = w.get_text(" ", strip=True)
            corrente = "presidente" if txt.startswith("Presidente") else "vicepresidenti" if txt.startswith("Vicepresidenti") else "consiglio"
        elif t == "image.default" and corrente:
            gruppi[corrente].append(persona(w))
    yaml.safe_dump(gruppi, open(R / "_data/organigramma.yml", "w"), allow_unicode=True,
                   sort_keys=False, width=1000)

    s = BeautifulSoup(open(RIF / "mirror/organigramma_consigli-precedenti.html").read(), "lxml")
    root = s.select_one("[data-elementor-type=wp-page]")
    consigli = []
    for w in root.select("[data-widget_type='text-editor.default']"):
        txt = w.get_text(" ", strip=True)
        if re.fullmatch(r"\d{4}\s*[-–]\s*\d{4}", txt):
            consigli.append({"anni": txt.replace(" ", ""), "cariche": []})
            continue
        if not consigli or not txt:
            continue
        p = w.find("p")
        b = p.find("b") or p.find("strong")
        carica = b.get_text(strip=True) if b else ""
        if b:
            b.decompose()
        nomi = [x.strip() for x in p.get_text("\n").split("\n") if x.strip()]
        consigli[-1]["cariche"].append({"carica": carica.capitalize(), "nomi": nomi})
    yaml.safe_dump(consigli, open(R / "_data/consigli-precedenti.yml", "w"), allow_unicode=True, sort_keys=False, width=1000)
    print("organigramma ok, consigli precedenti:", len(consigli))


# ---------- caratteri ----------
def caratteri():
    righe = []
    for nome in ("cabin", "inter"):
        css = (RIF / f"css/{nome}.css").read_text()
        for blocco in re.findall(r"@font-face\s*{[^}]+}", css):
            if "U+0000-00FF" not in blocco or "font-style: normal" not in blocco:
                continue
            url = re.search(r"url\(([^)]+\.woff2)\)", blocco).group(1)
            f = R / "assets/fonts" / url.split("/")[-1]
            scarica(url, f)
            peso = re.search(r"font-weight:\s*(\d+)", blocco).group(1)
            fam = re.search(r"font-family:\s*'([^']+)'", blocco).group(1)
            righe.append(f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{peso};font-display:swap;"
                         f"src:url(/assets/fonts/{f.name}) format('woff2');}}")
    (R / "assets/css/fonts.css").write_text("/* Cabin (titoli) e Inter (testo), sottoinsieme latin, come sul sito originale */\n" + "\n".join(righe) + "\n")
    print("caratteri:", len(righe))


if __name__ == "__main__":
    caratteri()
    rd = articoli()
    pagine()
    organigramma()
    # grafica
    for u in ["2024/01/FT_logo.png", "2024/01/cropped-FT_logo.Square-192x192.png", "2024/01/cropped-FT_logo.Square-32x32.png",
              "2024/01/cropped-FT_logo.Square-180x180.png", "2024/01/27834.jpg", "2023/04/breadcrumb-bg.png"]:
        p = locale("https://www.fisicatecnica.org/wp-content/uploads/" + u)
        riduci(p, 2000)
    print("redirect articoli:", rd)
    if MANCANTI:
        print("FILE NON SCARICATI:", *MANCANTI, sep="\n  ")
