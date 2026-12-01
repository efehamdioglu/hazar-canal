# -*- coding: utf-8 -*-
"""Hazar Canal: çok dilli statik site üretici.

Çalıştır:  python build.py
Okur:      content/settings.json, content/site.json, content/perfumes/*.json
Yazar:     site/ (Türkçe), site/<dil>/ ve site/admin/config.yml

İçerik bu dosyada DEĞİL, content/ klasöründedir ve düzenleme ekranından (site/admin) değiştirilir.
Bu dosya yalnızca sayfaların iskeletini tutar."""
import glob, html, json, os, struct

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "site")
CONTENT = os.path.join(HERE, "content")
REPO = "efehamdioglu/hazar-canal"  # düzenleme ekranının yazdığı GitHub deposu

# (dil kodu, klasör, dilin kendi adı, bayrak dosyası). Türkçe kökte durur ve Türkiye mağazasını
# (iyzico, Shopier) gösterir; diğer diller Etsy'ye yönlendirir.
LANGS = [
    ("tr", "", "Türkçe", "tr"),
    ("en", "en/", "English (UK)", "gb"),
    ("en", "en/", "English (US)", "us"),
    ("it", "it/", "Italiano", "it"),
    ("fr", "fr/", "Français", "fr"),
    ("es", "es/", "Español", "es"),
    ("de", "de/", "Deutsch", "de"),
    ("ar", "ar/", "العربية", "sa"),
    ("ja", "ja/", "日本語", "jp"),
]
CODES = list(dict.fromkeys(c for c, _, _, _ in LANGS))
RTL = {"ar"}
EXTRA_FONTS = {
    "ar": "&family=Amiri&family=IBM+Plex+Sans+Arabic:wght@400;500",
    "ja": "&family=Shippori+Mincho&family=Zen+Kaku+Gothic+New:wght@400;500",
}
X, E = "Extrait de Parfum", "Eau de Parfum"

e = html.escape


def read(*path):
    with open(os.path.join(CONTENT, *path), encoding="utf-8") as f:
        return json.load(f)


SET = read("settings.json")
SITE = read("site.json")
LANG, DIR, PRE = "tr", "", ""  # derleme sırasında dile göre değişir


def filled(v):
    return v not in (None, "", [], {})


def t(key, **kw):
    """Site metni. Seçili dilde boşsa Türkçesi kullanılır."""
    a, b = key.split(".")
    v = SITE.get(LANG, {}).get(a, {}).get(b)
    if not filled(v):
        v = SITE["tr"][a][b]
    return v.format(**kw) if kw else v


class Perfume:
    """content/perfumes/<slug>.json. Alanlar seçili dilden okunur; boşsa Türkçesine düşer."""

    def __init__(self, slug, data):
        self.slug, self.data = slug, data

    def __getitem__(self, key):
        v = self.data.get(LANG, {}).get(key)
        return v if filled(v) else self.data["tr"].get(key)

    def has(self, key):
        return filled(self[key])


def load_perfumes():
    ps = []
    for f in glob.glob(os.path.join(CONTENT, "perfumes", "*.json")):
        slug = os.path.splitext(os.path.basename(f))[0]
        with open(f, encoding="utf-8") as fh:
            ps.append(Perfume(slug, json.load(fh)))
    ps.sort(key=lambda p: (p.data["tr"].get("order") or 999, p.slug))
    return ps


P = load_perfumes()
BY = {p.slug: p for p in P}


def of_kind(k):
    return [p for p in P if p.data["tr"]["kind"] == k]


# ---------------------------------------------------------------- medya
def img_size(path):
    """JPEG / PNG boyutu (genişlik, yükseklik); okunamazsa None."""
    try:
        with open(path, "rb") as f:
            d = f.read(1 << 20)
        if d[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", d[16:24])
        i = 2
        while i < len(d) - 9:
            if d[i] != 0xFF:
                i += 1
                continue
            m = d[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", d[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", d[i + 2:i + 4])[0]
    except Exception:
        pass
    return None


def local(path):
    return os.path.join(OUT, path.lstrip("/").replace("/", os.sep))


def media(path, maxw=None):
    """İçerikteki medya yolunu sayfadan erişilen adrese çevirir. Pillow kuruluysa (yayın
    sırasında kuruludur) çok büyük yüklenen görselleri küçültülmüş bir kopyayla değiştirir."""
    if not path:
        return ""
    rel = path.lstrip("/")
    if maxw and rel.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        src = local(rel)
        size = img_size(src)
        big = (size and size[0] > maxw) or (os.path.exists(src) and os.path.getsize(src) > 900_000)
        if big:
            try:
                from PIL import Image
                name = os.path.splitext(os.path.basename(rel))[0] + f"-{maxw}.jpg"
                dst = os.path.join(OUT, "media", "_opt", name)
                if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    im = Image.open(src)
                    im = im.convert("RGB")
                    if im.width > maxw:
                        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
                    im.save(dst, "JPEG", quality=85, optimize=True, progressive=True)
                rel = "media/_opt/" + name
            except Exception:
                pass
    return PRE + rel


def video(src, poster, label=None, hero=False):
    a11y = f'aria-label="{e(label)}"' if label else 'aria-hidden="true"'
    return (f'<video muted loop playsinline{" autoplay" if hero else ""} preload="none" '
            f'poster="{media(poster, 2000)}" data-src="{media(src)}" {a11y}></video>')


def preview(p):
    """Parfümün atmosferik görseli: sahne fotoğrafı varsa o, yoksa film kapağı, o da yoksa şişe."""
    return media(p["image"] or p["poster"] or p["bottle"], 1200)


# ---------------------------------------------------------------- parçalar
def kind(p_or_str):
    k = p_or_str if isinstance(p_or_str, str) else p_or_str["kind"]
    return f'<span lang="fr">{e(k)}</span>'


def kind_line(p):
    if p["unisex"]:
        return e(t("ui.kind_unisex")).replace("{kind}", kind(p))
    return kind(p)


def ext(href, label, cls="btn"):
    return f'<a class="{cls}" href="{e(href)}" target="_blank" rel="noopener">{e(label)}<span class="sr"> {e(t("ui.new_tab"))}</span></a>'


def buy_links(p):
    """(etiket, adres) listesi. Türkçe sayfa Türkiye mağazasını, diğer diller varsa Etsy'yi gösterir."""
    if LANG != "tr" and p["etsy"]:
        return [(t("buy.etsy"), p["etsy"])]
    tr = [(k, p[k]) for k in ("iyzico", "shopier") if p[k]]
    if len(tr) > 1:
        return [(t("buy." + k), u) for k, u in tr]
    if tr:
        return [(t("buy.buy"), tr[0][1])]
    return [(t("buy.etsy"), p["etsy"])] if p["etsy"] else []


def buy(p, mode="full"):
    """mode: full (düğme + ikinci bağlantı), one (tek düğme), row (koleksiyon dizini satırı)."""
    first_cls = "row__buy" if mode == "row" else "btn btn--solid"
    rest_cls = "row__buy" if mode == "row" else "link"
    links = buy_links(p)[:1] if mode == "one" else buy_links(p)
    out = "".join(ext(u, l, first_cls if k == 0 else rest_cls) for k, (l, u) in enumerate(links))
    return f'<div class="row__buys">{out}</div>' if mode == "row" else out


def lang_menu(fname):
    cur = next(l for l in LANGS if l[0] == LANG)
    items = "".join(
        f'<li><a href="{PRE}{d}{fname}" lang="{c}" hreflang="{c}" data-flag="{f}"{" aria-current=" + chr(34) + "true" + chr(34) if c == LANG else ""}>'
        f'<img class="flag" src="{PRE}assets/flags/{f}.svg" alt="" width="20" height="15">{e(n)}</a></li>'
        for c, d, n, f in LANGS)
    return (f'<details class="lang"><summary aria-label="{e(t("ui.language"))}: {e(cur[2])}">'
            f'<img class="flag" src="{PRE}assets/flags/{cur[3]}.svg" alt="" width="20" height="15"><span>{LANG.upper()}</span></summary>'
            f'<ul>{items}</ul></details>')


def header(cur, fname):
    def a(href, label):
        c = ' aria-current="page"' if href == cur else ""
        return f'<a href="{href}"{c}>{e(label)}</a>'

    def col(title_html, items):
        lis = "".join(f'<li data-p="{p.slug}"><a href="{p.slug}.html">{e(p["name"])}</a></li>' for p in items)
        return f'<div><h3 class="cap">{title_html}</h3><ul>{lis}</ul></div>' if items else ""

    sound = (f'<button type="button" class="sound" aria-pressed="false">'
             f'<i aria-hidden="true"><span></span><span></span><span></span></i>{e(t("ui.sound"))}</button>') if SET.get("audio") else ""
    menu = lang_menu(fname)
    return f'''<a class="skip" href="#icerik">{e(t("ui.skip"))}</a>
<header class="top">
  <div class="wrap top__in">
    <a class="brand" href="index.html" aria-label="{e(t("ui.home_aria"))}" lang="tr" dir="ltr">Hazar Canal</a>
    <nav class="nav" aria-label="{e(t("ui.nav_aria"))}">
      <button type="button" class="nav__btn" aria-expanded="false" aria-controls="mega">{e(t("nav.collection"))}</button>
      {a("test.html", t("nav.quiz"))}
      <a href="index.html#deneme-seti">{e(t("nav.tester"))}</a>
      <a href="index.html#atolye">{e(t("nav.atelier"))}</a>
    </nav>
    <div class="tools">
      {menu}{sound}
      <button type="button" class="burger" aria-expanded="false" aria-controls="mega" aria-label="{e(t("ui.menu"))}"><span></span><span></span></button>
    </div>
  </div>
</header>
<div class="mega" id="mega" hidden>
  <div class="wrap mega__in">
    {col(kind(X), of_kind(X))}
    {col(kind(E), of_kind(E))}
    <div>
      <h3 class="cap">{e(t("nav.discover"))}</h3>
      <ul>
        <li><a href="test.html">{e(t("nav.quiz"))}</a></li>
        <li><a href="index.html#deneme-seti">{e(t("nav.tester"))}</a></li>
        <li><a href="index.html#atolye">{e(t("nav.atelier"))}</a></li>
      </ul>
      <div class="mega__tools">{menu}{sound}</div>
    </div>
  </div>
</div>'''


def footer():
    def col(title_html, items):
        if not items:
            return ""
        return f'<div><h3 class="cap">{title_html}</h3><ul>' + "".join(f'<li><a href="{e(h)}"{x}>{e(l)}</a></li>' for l, h, x in items) + "</ul></div>"
    blank = ' target="_blank" rel="noopener"'
    contact = [(SET["email"], "mailto:" + SET["email"], "")] if SET.get("email") else []
    if SET.get("instagram"): contact.append(("Instagram", SET["instagram"], blank))
    if SET.get("tiktok"): contact.append(("TikTok", SET["tiktok"], blank))
    audio = f'<audio id="hc-audio" src="{media(SET["audio"])}" preload="none" loop></audio>' if SET.get("audio") else ""
    return f'''<footer class="foot">
  <div class="wrap">
    <div class="foot__grid">
      <div><a class="brand" href="index.html" lang="tr" dir="ltr">Hazar Canal</a>
        <p class="it mute" style="margin-top:1.5rem">{e(t("outro.tag"))}</p></div>
      {col(kind(X), [(p["name"], p.slug + ".html", "") for p in of_kind(X)])}
      {col(kind(E), [(p["name"], p.slug + ".html", "") for p in of_kind(E)])}
      {col(e(t("nav.discover")), [(t("nav.quiz"), "test.html", ""), (t("nav.tester"), "index.html#deneme-seti", ""), (t("nav.atelier"), "index.html#atolye", "")])}
      {col(e(t("nav.contact")), contact)}
    </div>
    <div class="foot__base"><span>© Hazar Canal</span><span>{e(t("foot.base"))}</span></div>
  </div>
</footer>
{audio}
<script src="{PRE}assets/app.js" defer></script>'''


def page(fname, title, desc, body, accent="", cur="", ogimg=None):
    base = SET["site_url"].rstrip("/") + "/"
    alts = "".join(f'<link rel="alternate" hreflang="{c}" href="{base}{d}{fname}">\n'
                   for c, d in dict((c, d) for c, d, _, _ in LANGS).items())
    accents = "".join(f'[data-p="{p.slug}"]{{--accent:{p["accent"]}}}' for p in P if p["accent"])
    og = f'<meta property="og:image" content="{base}{ogimg[len(PRE):]}">' if ogimg else ""
    doc = f'''<!doctype html>
<html lang="{LANG}" dir="{"rtl" if LANG in RTL else "ltr"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="theme-color" content="#0b0a09">
{'<meta name="robots" content="noindex">' if SET.get("noindex") else ''}
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
{og}
{alts}<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%230b0a09'/%3E%3Cpath d='M20 16v32M44 16v32M20 32h24M32 8v48' stroke='%23c9c2b2' stroke-width='3' fill='none'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Jost:wght@400;500&family=Libre+Caslon+Display&family=Sorts+Mill+Goudy:ital@0;1{EXTRA_FONTS.get(LANG, "")}&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{PRE}assets/style.css">
<style>{accents}</style>
</head>
<body{f' data-p="{accent}"' if accent else ''}>
{header(cur, fname)}
<main id="icerik">
{body}
</main>
{footer()}
</body>
</html>
'''
    with open(os.path.join(OUT, DIR, fname), "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)


def invite():
    return f'''<section class="invite" aria-labelledby="inv-h">
  <div class="wrap invite__in rv">
    <div><h2 class="head it" id="inv-h">{e(t("invite.title"))}</h2>
      <p>{e(t("invite.text"))}</p></div>
    <a class="btn btn--solid" href="test.html">{e(t("nav.quiz"))}</a>
  </div>
</section>'''


# ------------------------------------------------------------------ ANA SAYFA
def home():
    hero = BY.get(SET.get("hero")) or P[0]

    def row(k, p):
        badge = "".join(f'<span class="row__badge" lang="en" dir="ltr">{e(b)}</span>' for b in p["badges"] or [])
        return f'''<article class="row rv" data-p="{p.slug}" data-i="{k}" data-tag="{e(p["tagline"] or "")}" data-kind="{e(p["kind"])}">
        <img class="row__thumb" src="{preview(p)}" alt="" loading="lazy">
        <span class="row__no" aria-hidden="true">{k + 1:02d}</span>
        <div class="row__main">
          <h3 class="name row__name"><a href="{p.slug}.html">{e(p["name"])}<span class="sr"> {e(p["kind"])}</span></a></h3>
          <p class="row__notes">{e(p["notes_card"] or "")}</p>{badge}
        </div>
        {buy(p, "row")}
      </article>'''

    def group(k):
        items = of_kind(k)
        if not items:
            return ""
        return f'<p class="cap index__group">{kind(k)}</p>' + "".join(row(P.index(p), p) for p in items)

    stage = "".join(f'<img src="{preview(p)}" alt="" loading="lazy">' for p in P)

    def film(f, cls):
        p = BY.get(f.get("perfume"))
        if not p or not f.get("video"):
            return ""
        return f'''<article class="film {cls} rv" data-p="{p.slug}">
        {video(f["video"], f.get("poster"), t("alt.film", name=p["name"]))}
        <div class="film__cap">
          <h3 class="name">{e(p["name"])}</h3>
          <p>{e(p["film_caption"] or p["tagline"] or "")}</p>
          <a class="link" href="{p.slug}.html">{e(t("ui.explore_scent"))}</a>
        </div>
      </article>'''

    films = SET.get("films") or []
    films_html = ""
    if films:
        rest = "".join(film(f, "film--port" if f.get("portrait") else "film--land") for f in films[1:])
        films_html = f'''<section class="sec sec--tight" aria-label="{e(t("home.films"))}">
  <div class="wrap films">
    {film(films[0], "film--wide")}
    {f'<div class="films__row">{rest}</div>' if rest else ''}
  </div>
</section>'''

    hero_media = (video(hero["video"], hero["poster"], hero=True) if hero["video"]
                  else f'<img src="{media(hero["image"], 2000)}" alt="">')
    tester_buy = ext(SET["tester_url"], t("buy.buy"), "btn btn--solid") if SET.get("tester_url") else ""
    follow = "".join(ext(SET[k], n, "link") for k, n in (("instagram", "Instagram"), ("tiktok", "TikTok")) if SET.get(k))

    body = f'''<section class="hero" data-p="{hero.slug}" aria-labelledby="hero-h">
  <div class="hero__media">{hero_media}</div>
  <div class="wrap hero__in">
    <div>
      <p class="hero__kind">{kind_line(hero)}</p>
      <h1 class="hero-name" id="hero-h">{e(hero["name"])}</h1>
      <p class="hero__tag">{e(hero["tagline"] or "")}</p>
    </div>
    <div class="hero__side"><div class="acts">{buy(hero)}<a class="link" href="{hero.slug}.html">{e(t("ui.view"))}</a></div></div>
  </div>
</section>

<section class="sec" id="atolye" aria-labelledby="at-h">
  <div class="wrap house">
    <div class="house__text rv">
      <span class="spear" aria-hidden="true"></span>
      <h2 class="cap" id="at-h">{e(t("craft.design_title"))}</h2>
      <p class="lead">{e(t("craft.design_text"))}</p>
      <h3 class="cap" style="margin-top:1rem">{e(t("craft.oils_title"))}</h3>
      <p class="mute" style="max-width:40ch">{e(t("craft.oils_text"))}</p>
    </div>
    <figure class="house__fig rv" style="--d:.15s"><img src="{media(SET["sketch"], 1200)}" alt="{e(t("home.sketch_alt"))}" loading="lazy"><figcaption>{e(t("home.sketch_cap"))}</figcaption></figure>
    <ul class="claims rv">
      <li>{e(t("claims.c1"))}</li>
      <li>{e(t("claims.c2"))}</li>
      <li>{e(t("claims.c3"))}<span>{e(t("claims.c4"))}</span></li>
      <li>{e(t("claims.c5"))}<span>{e(t("claims.c6"))}</span></li>
    </ul>
  </div>
</section>

<section class="sec sec--tight" id="koleksiyon" aria-labelledby="kol-h">
  <div class="wrap">
    <div class="sec__head rv"><h2 class="head" id="kol-h">{e(t("home.collection"))}</h2></div>
    <div class="index">
      <div class="index__list">
        {group(X)}
        {group(E)}
      </div>
      <aside class="index__stage" aria-hidden="true">
        <div class="stage__frame">{stage}</div>
        <p class="stage__cap"><i id="stage-tag"></i><span id="stage-kind" lang="fr"></span></p>
      </aside>
    </div>
  </div>
</section>

{films_html}

{invite()}

<section class="sec sec--bone on-bone" id="deneme-seti" aria-labelledby="ds-h">
  <div class="wrap split">
    <figure class="split__img rv"><img src="{media(SET["lineup"], 1400)}" alt="{e(t("tester.alt"))}" loading="lazy"></figure>
    <div class="split__body rv" style="--d:.15s">
      <h2 class="head" id="ds-h">{e(t("tester.title"))}</h2>
      <p>{e(t("tester.text"))}</p>
      <p class="small">{e(t("tester.contents"))}</p>
      {tester_buy}
    </div>
  </div>
</section>

<section class="outro" aria-labelledby="out-h">
  <div class="wrap rv">
    <span class="spear" aria-hidden="true"></span>
    <h2 class="sr" id="out-h">Hazar Canal</h2>
    <img class="mark" src="{media(SET["logo"])}" alt="Hazar Canal" loading="lazy">
    <p class="lead">{e(t("outro.tag"))}</p>
    <p class="cap" style="margin-top:4rem">{e(t("outro.follow"))}</p>
    <div class="follow" style="margin-top:1rem">{follow}</div>
  </div>
</section>'''
    page("index.html", t("home.title"), t("home.desc"), body, cur="index.html",
         ogimg=media(hero["poster"] or hero["image"]))


# ------------------------------------------------------------------ ÜRÜN SAYFASI
def gallery_html(p):
    imgs = [g for g in (p["gallery"] or []) if g]
    if not imgs:
        return ""
    alt = e(t("alt.world", name=p["name"]))

    def fig(g, cls):
        return f'<figure class="{cls} rv"><img src="{media(g, 1800)}" alt="{alt}" loading="lazy"></figure>'

    if len(imgs) == 1:
        # Tek görsel, yanında sloganla durur; dikey görsel dar sütuna, yatay görsel geniş sütuna.
        size = img_size(local(imgs[0]))
        quote = '<figure class="{c} g-quote rv"><blockquote>' + e(p["tagline"] or "") + "</blockquote></figure>"
        if size and size[1] > size[0]:
            figs = fig(imgs[0], "g-5") + quote.replace("{c}", "g-7")
        else:
            figs = quote.replace("{c}", "g-5") + fig(imgs[0], "g-7")
    else:
        figs = "".join(fig(g, "g-6") for g in imgs)
    return f'<section class="sec sec--tight" aria-label="{e(t("aria.gallery"))}"><div class="wrap gallery">{figs}</div></section>'


def product(p):
    i = P.index(p)
    s = p.slug
    prev, nxt = P[i - 1], P[(i + 1) % len(P)]
    full = f'{p["name"]} {p["kind"]}'
    tag = p["tagline"] or ""
    if p["video"]:
        hero_media = video(p["video"], p["poster"], hero=True)
    else:
        hero_media = f'<img src="{media(p["image"] or p["bottle"], 2000)}" alt="{e(full)}">'
    og = media(p["poster"] or p["image"] or p["bottle"])
    split = " hero--split" if p["portrait"] and p["video"] else ""
    meta = f'<p class="hero__meta small">{e(p["chips"])}</p>' if p.has("chips") else ""
    badges = "".join(f'<p class="row__badge" lang="en" dir="ltr">{e(b)}</p>' for b in p["badges"] or [])
    body = f'''<section class="hero{split}" aria-labelledby="p-h">
  <div class="hero__media">{hero_media}</div>
  <div class="{'' if split else 'wrap '}hero__in">
    <div>
      <p class="hero__kind">{kind_line(p)}</p>
      <h1 class="hero-name" id="p-h">{e(p["name"])}</h1>
      <p class="hero__tag">{e(tag)}</p>
      {meta}{badges}
    </div>
    <div class="hero__side">
      <div class="acts">{buy(p)}</div>
      <p class="hero__ticks">{e(t("misc.ticks"))}</p>
    </div>
  </div>
</section>'''

    facts = [(t("fact.kind"), kind(p))]
    if p["unisex"]: facts.append((t("fact.gender"), e(t("ui.unisex"))))
    if p.has("character"): facts.append((t("fact.character"), e(p["character"])))
    o = BY.get(p["sister"] or "")
    if o:
        facts.append((t("fact.other"), f'<a class="link" href="{o.slug}.html">{e(o["name"])} {kind(o)}</a>'))
    facts_html = '<dl class="facts rv">' + "".join(f'<div><dt class="cap">{e(k)}</dt><dd>{v}</dd></div>' for k, v in facts) + "</dl>"
    story = p["story"] or [tag]
    story_html = "".join(f"<p>{e(x)}</p>" for x in story if x)
    if p.has("big"): story_html += f'<p class="big">{e(p["big"])}</p>'
    if p.has("closing"): story_html += '<p class="it mute">' + "<br>".join(e(x) for x in p["closing"]) + "</p>"
    lead = " story__text--lead" if len(story) <= 2 else ""
    body += f'''
<section class="sec" aria-label="{e(t("aria.story"))}">
  <div class="wrap story">
    {facts_html}
    <div class="story__text{lead} rv" style="--d:.1s">{story_html}</div>
  </div>
</section>'''

    if p.has("bottle") and (p.has("love") or p.has("character")):
        cover = bool(p["bottle_fill"])
        alt = t("alt.sketches") if cover else t("alt.bottle", name=p["name"])
        if p.has("love"):
            inner = (f'<h2 class="head" id="love-h">{e(p["love_title"] or t("love.title"))}</h2>'
                     f'<ul>{"".join(f"<li>{e(x)}</li>" for x in p["love"])}</ul>'
                     + (f'<p class="lead love__end">{e(p["love_end"])}</p>' if p.has("love_end") else ""))
        else:
            inner = (f'<h2 class="cap" id="love-h">{e(t("fact.character"))}</h2>'
                     f'<p class="head" style="margin-top:1rem">{e(p["character"])}</p>')
        body += f'''
<section class="sec sec--bone on-bone" aria-labelledby="love-h">
  <div class="wrap love">
    <figure class="love__img{' love__img--cover' if cover else ''} rv"><img src="{media(p["bottle"], 1200)}" alt="{e(alt)}" loading="lazy"></figure>
    <div class="love__body rv" style="--d:.15s">
      {inner}
      <div class="acts">{buy(p, "one")}</div>
    </div>
  </div>
</section>'''

    if p.has("notes_top") or p.has("notes_heart") or p.has("notes_base"):
        rows = [(t("notes.top"), p["notes_top"]), (t("notes.heart"), p["notes_heart"]), (t("notes.base"), p["notes_base"])]
    else:
        rows = [(None, p["notes"] or p["notes_card"])]
    rows = [(l, n) for l, n in rows if n]
    if rows:
        rows_html = "".join(
            f'<div class="notes__row">{f"""<p class="cap">{e(l)}</p>""" if l else ""}<p>{e(n)}</p></div>' for l, n in rows)
        body += f'''
<section class="sec" aria-labelledby="n-h">
  <div class="wrap notes">
    <div class="notes__head rv"><h2 class="cap" id="n-h">{e(t("notes.title"))}</h2></div>
    <div class="notes__body rv" style="--d:.1s">{rows_html}</div>
  </div>
</section>'''

    body += gallery_html(p)
    body += f'''
<section class="sec sec--tight" aria-label="{e(t("nav.atelier"))}">
  <div class="wrap"><div class="craft rv">
    <div><h2>{e(t("craft.design_title"))}</h2><p>{e(t("craft.design_text"))}</p></div>
    <div><h2>{e(t("craft.oils_title"))}</h2><p>{e(t("craft.oils_text"))}</p></div>
  </div></div>
</section>
{invite()}
<nav class="sister" aria-label="{e(t("ui.other_perfumes"))}">
  <a href="{prev.slug}.html" data-p="{prev.slug}"><em>{e(t("ui.prev"))}</em><span class="name">{e(prev["name"])}</span><em>{kind(prev)}</em></a>
  <a href="{nxt.slug}.html" data-p="{nxt.slug}"><em>{e(t("ui.next"))}</em><span class="name">{e(nxt["name"])}</span><em>{kind(nxt)}</em></a>
</nav>
<div class="buybar"><strong>{e(p["name"])}</strong>{buy(p, "one")}</div>'''
    desc = f'{full}. {tag.rstrip(".。")}. {t("notes.desc_label")}: {"; ".join(n for _, n in rows)}.'
    page(s + ".html", f"{full} | Hazar Canal", desc, body, accent=s, ogimg=og)


# ------------------------------------------------------------------ KİŞİLİK TESTİ
# Testin puanlaması bu beş parfüme bağlıdır. Yeni eklenen bir parfüm teste kendiliğinden girmez.
WEIGHTS = {
    "q1a1": {"Barbaros": 2, "Arora": 1}, "q1a2": {"Devil": 2, "Atlas": 1}, "q1a3": {"Atlas": 2, "Sahmaran": 1},
    "q2a1": {"Barbaros": 2}, "q2a2": {"Devil": 3, "Atlas": 1}, "q2a3": {"Sahmaran": 3}, "q2a4": {"Atlas": 3}, "q2a5": {"Arora": 3, "Devil": 1},
    "q3a1": {"Barbaros": 2, "Arora": 1}, "q3a2": {"Sahmaran": 1, "Arora": 1, "Barbaros": 1}, "q3a3": {"Devil": 2, "Atlas": 2},
    "q4a1": {"Devil": 3}, "q4a2": {"Barbaros": 3}, "q4a3": {"Atlas": 3}, "q4a4": {"Sahmaran": 3}, "q4a5": {"Arora": 3},
    "q5a1": {"Arora": 3, "Devil": 1}, "q5a2": {"Atlas": 3, "Sahmaran": 1}, "q5a3": {"Sahmaran": 3}, "q5a4": {"Barbaros": 2, "Arora": 1},
    "q6a1": {"Devil": 2, "Arora": 1}, "q6a2": {"Atlas": 2}, "q6a3": {"Sahmaran": 2}, "q6a4": {"Barbaros": 2},
    "q7a1": {"Barbaros": 2}, "q7a2": {"Devil": 3}, "q7a3": {"Arora": 3}, "q7a4": {"Atlas": 3},
    "q8a1": {"Barbaros": 2, "Arora": 1}, "q8a2": {"Devil": 3, "Atlas": 1}, "q8a3": {"Barbaros": 2}, "q8a4": {"Sahmaran": 3}, "q8a5": {"Arora": 3},
    "q9a1": {"Barbaros": 2}, "q9a2": {"Devil": 2}, "q9a3": {"Atlas": 2}, "q9a4": {"Arora": 2}, "q9a5": {"Sahmaran": 2},
    "q10a1": {"Barbaros": 2}, "q10a2": {"Arora": 3}, "q10a3": {"Barbaros": 2}, "q10a4": {"Atlas": 3}, "q10a5": {"Devil": 2, "Arora": 1},
    "q11a1": {"Barbaros": 2}, "q11a2": {"Arora": 2}, "q11a3": {"Devil": 2}, "q11a4": {"Sahmaran": 2}, "q11a5": {"Atlas": 2},
    "q12a1": {"Arora": 3}, "q12a2": {"Sahmaran": 2}, "q12a3": {"Atlas": 3}, "q12a4": {"Devil": 2}, "q12a5": {"Barbaros": 2},
}
RESULT_KEYS = {"Devil": "devil", "Barbaros": "barbaros", "Sahmaran": "sahmaran", "Arora": "arora", "Atlas": "atlas"}


def quiz():
    # Sorular ve şıkların SAYISI Türkçedeki ile aynı kalmalı; puanlama sıraya göre yapılır.
    src = SITE["tr"]["quiz"]["questions"]
    loc = SITE.get(LANG, {}).get("quiz", {}).get("questions") or []
    total = len(src)
    qs = ""
    for n, q0 in enumerate(src, 1):
        q1 = loc[n - 1] if n - 1 < len(loc) else {}
        question = q1.get("question") or q0["question"]
        opts1 = q1.get("options") or []
        opts = [(opts1[k] if k < len(opts1) and opts1[k] else o) for k, o in enumerate(q0["options"])]
        o = "".join(
            f'<label class="opt"><input type="radio" name="q{n}" value="q{n}a{k}"><span class="k" aria-hidden="true">{chr(64 + k)}</span><span>{e(x)}</span></label>'
            for k, x in enumerate(opts, 1))
        qs += f'''<div class="q" hidden>
        <p class="cap" aria-hidden="true" dir="ltr">{n:02d} / {total}</p>
        <fieldset>
        <legend><span class="sr">{e(t("quiz.q_sr", n=n, total=total))} </span>{e(question)}</legend>
        <div class="opts">{o}</div></fieldset></div>'''
    perfumes = {}
    for k, s in RESULT_KEYS.items():
        p = BY.get(s)
        if not p:
            continue
        links = buy_links(p)
        perfumes[k] = dict(slug=s, name=p["name"], desc=p["quiz_result"] or p["tagline"] or "",
                           url=links[0][1] if links else p.slug + ".html", buy=links[0][0] if links else t("ui.view"))
    weights = {q: {k: v for k, v in w.items() if k in perfumes} for q, w in WEIGHTS.items()}
    data = json.dumps({"weights": weights, "perfumes": perfumes,
                       "strings": {"next": t("quiz.next"), "show": t("quiz.show")}}, ensure_ascii=False)
    body = f'''<section class="quiz" id="quiz" aria-labelledby="quiz-h">
  <div class="quiz__bar" aria-hidden="true"><i></i></div>
  <div class="quiz__stage"><div class="wrap"><div class="quiz__in">
    <div class="quiz__intro">
      <p class="cap">{e(t("quiz.count"))}</p>
      <h1 class="head" id="quiz-h">{e(t("quiz.title"))}</h1>
      <p class="lead">{e(t("quiz.intro"))}</p>
      <button type="button" class="btn btn--solid" id="q-start">{e(t("quiz.start"))}</button>
    </div>
    {qs}
    <div class="quiz__nav" hidden>
      <button type="button" class="link" id="q-back">{e(t("quiz.back"))}</button>
      <button type="button" class="btn btn--solid" id="q-next" disabled>{e(t("quiz.next"))}</button>
    </div>
    <div class="quiz__result" hidden aria-live="polite">
      <p class="cap">{e(t("quiz.result_cap"))}</p>
      <h2 class="hero-name" id="r-name" tabindex="-1"></h2>
      <p class="lead" id="r-desc"></p>
      <div class="acts">
        <a class="btn btn--solid" id="r-page" href="#">{e(t("quiz.view"))}</a>
        <a class="link" id="r-buy" href="#" target="_blank" rel="noopener"></a>
        <button type="button" class="link" id="r-again">{e(t("quiz.again"))}</button>
      </div>
      <ul class="scores" id="r-scores" aria-label="{e(t("quiz.scores_aria"))}"></ul>
    </div>
    <noscript><p>{e(t("quiz.noscript"))}</p></noscript>
  </div></div></div>
</section>
<script type="application/json" id="quiz-data">{data}</script>'''
    page("test.html", f'{t("quiz.page_title")} | Hazar Canal', t("quiz.desc"), body, cur="test.html")


# ------------------------------------------------------------------ DÜZENLEME EKRANI
def admin():
    """site/admin/config.yml dosyasını içerikten üretir, böylece ekrandaki alanlar her zaman
    içerikle uyumlu kalır. (JSON, geçerli YAML'dır.)"""
    def S(name, label, **kw):
        return dict(name=name, label=label, widget="string", required=False, **kw)

    def TX(name, label, **kw):
        return dict(name=name, label=label, widget="text", required=False, **kw)

    def IMG(name, label, **kw):
        return dict(name=name, label=label, widget="image", required=False, **kw)

    def FILE(name, label, **kw):
        return dict(name=name, label=label, widget="file", required=False, **kw)

    D = dict(i18n="duplicate")  # her dilde aynı
    TRN = dict(i18n=True)       # dile göre çevrilir
    rel = dict(widget="relation", collection="perfumes", value_field="{{slug}}",
               display_fields=["{{name}} ({{kind}})"], search_fields=["name"], required=False)

    perfume_fields = [
        dict(S("name", "Parfümün adı", hint="Örnek: Atlas. Tüm dillerde aynı yazılır."), required=True, **D),
        dict(name="kind", label="Tür", widget="select", options=[X, E], default=X, **D),
        dict(name="order", label="Sıra", widget="number", value_type="int", default=99, required=False,
             hint="Koleksiyon listesinde kaçıncı sırada görüneceği. Küçük sayı önce gelir.", **D),
        dict(name="unisex", label="Unisex", widget="boolean", default=True, required=False, **D),
        dict(name="accent", label="Parfümün rengi", widget="color", required=False,
             hint="Adın, alıntıların ve vurgu çizgilerinin rengi. Şişenin rengine yakın, canlı bir ton seçin.", **D),
        IMG("image", "Sahne fotoğrafı", hint="Şişenin atmosferik fotoğrafı. Koleksiyon listesinde ve film yoksa sayfanın tepesinde görünür.", **D),
        FILE("video", "Film (mp4)", hint="İsteğe bağlı. Kısa, sessiz, döngüye uygun bir mp4. 25 MB altında tutun.", **D),
        IMG("poster", "Film kapağı", hint="Film yüklenene kadar görünen kare. Film varsa mutlaka ekleyin.", **D),
        dict(name="portrait", label="Film dikey mi?", widget="boolean", default=False, required=False,
             hint="Telefonla dik çekilmiş filmlerde açın.", **D),
        IMG("bottle", "Ürün fotoğrafı", hint="Düz zeminli şişe fotoğrafı. Açık renkli bölümde görünür.", **D),
        dict(name="bottle_fill", label="Ürün fotoğrafı çerçeveyi doldursun", widget="boolean", default=False, required=False,
             hint="Beyaz zeminli şişe fotoğrafında kapalı bırakın.", **D),
        dict(name="gallery", label="Ek görseller", widget="list", required=False, field=dict(name="image", label="Görsel", widget="image"),
             hint="İsteğe bağlı. Bir görsel eklerseniz yanında slogan durur; iki görsel yan yana dizilir.", **D),
        dict(name="badges", label="Rozetler", widget="list", required=False, field=dict(name="badge", label="Rozet", widget="string"),
             hint="İsteğe bağlı kısa notlar. Örnek: Alcohol Free.", **D),
        dict(S("iyzico", "iyzico bağlantısı", hint="Türkçe sayfada 'iyzico ile satın al' düğmesi buraya gider."), **D),
        dict(S("shopier", "Shopier bağlantısı", hint="Türkçe sayfada 'Shopier ile satın al' düğmesi buraya gider."), **D),
        dict(S("etsy", "Etsy bağlantısı", hint="Yabancı dillerdeki sayfalarda satın alma düğmesi buraya gider. Boşsa Shopier kullanılır."), **D),
        dict(name="sister", label="Diğer yorumu", hint="Aynı kokunun diğer türü (Extrait / Eau de Parfum) varsa seçin.", **rel, **D),
        dict(S("tagline", "Slogan", hint="Adın hemen altındaki tek cümle."), **TRN),
        dict(S("chips", "Üç kelimeyle", hint="Virgülle ayırın. Örnek: Odunsu, derin, tanrısal"), **TRN),
        dict(S("character", "Koku karakteri", hint="İsteğe bağlı. Virgülle ayırın."), **TRN),
        dict(name="story", label="Hikâye", widget="list", required=False, field=dict(name="p", label="Paragraf", widget="text"),
             hint="Her kutu bir paragraf. Boş bırakılırsa slogan kullanılır.", **TRN),
        dict(S("big", "Vurgulu cümle", hint="İsteğe bağlı. Hikâyenin sonunda büyük ve renkli yazılır."), **TRN),
        dict(name="closing", label="Kapanış satırları", widget="list", required=False, field=dict(name="line", label="Satır", widget="string"), **TRN),
        dict(S("love_title", "'Bunu seversin eğer' başlığı", hint="Boş bırakılırsa standart başlık kullanılır."), **TRN),
        dict(name="love", label="'Bunu seversin eğer' maddeleri", widget="list", required=False, field=dict(name="item", label="Madde", widget="string"), **TRN),
        dict(S("love_end", "Maddelerin altındaki cümle"), **TRN),
        dict(S("notes_card", "Notalar (liste görünümü)", hint="Koleksiyon listesinde adın altında görünür. Virgülle ayırın."), **TRN),
        dict(S("notes", "Notalar (ürün sayfası)", hint="Üst / kalp / dip ayrımı yoksa bunu doldurun. Virgülle ayırın."), **TRN),
        dict(S("notes_top", "Üst notalar", hint="Ayrım varsa bu üçünü doldurun, yukarıdakini boş bırakın."), **TRN),
        dict(S("notes_heart", "Kalp notaları"), **TRN),
        dict(S("notes_base", "Dip notaları"), **TRN),
        dict(S("film_caption", "Ana sayfadaki film yazısı", hint="Boşsa slogan kullanılır."), **TRN),
        dict(TX("quiz_result", "Kişilik testi sonuç yazısı", hint="Yalnızca testte yer alan parfümler için."), **TRN),
    ]

    GROUPS = {"ui": "Genel arayüz", "nav": "Menü", "buy": "Satın alma düğmeleri", "home": "Ana sayfa", "craft": "Atölye",
              "claims": "Öne çıkan özellikler", "invite": "Test daveti", "tester": "Deneme seti", "outro": "Kapanış",
              "foot": "Alt bilgi", "fact": "Ürün sayfası başlıkları", "notes": "Nota başlıkları", "misc": "Güven satırı",
              "love": "'Bunu seversin eğer'", "aria": "Erişilebilirlik etiketleri", "alt": "Görsel açıklamaları",
              "quiz": "Kişilik testi"}

    def label_of(v):
        v = " ".join(str(v).split())
        return v if len(v) <= 48 else v[:46] + "…"

    site_fields = []
    for g, vals in SITE["tr"].items():
        subs = []
        for k, v in vals.items():
            if k == "questions":
                subs.append(dict(name="questions", label="Sorular", widget="list", i18n=True, allow_add=False, allow_remove=False,
                                 summary="{{question}}",
                                 hint="Soru ve şık sayısını değiştirmeyin; puanlama sıraya göre yapılır.",
                                 fields=[dict(name="question", label="Soru", widget="string"),
                                         dict(name="options", label="Şıklar", widget="list", field=dict(name="o", label="Şık", widget="string"))]))
            else:
                w = "text" if len(str(v)) > 70 else "string"
                hint = "Süslü parantez içindeki {…} kısımlara dokunmayın." if "{" in str(v) else None
                f = dict(name=k, label=label_of(v), widget=w, required=False, i18n=True)
                if hint: f["hint"] = hint
                subs.append(f)
        site_fields.append(dict(name=g, label=GROUPS.get(g, g), widget="object", collapsed=True, i18n=True, fields=subs))

    settings_fields = [
        dict(name="hero", label="Ana sayfanın tepesindeki parfüm", **rel),
        dict(name="films", label="Ana sayfadaki filmler", widget="list", required=False, summary="{{perfume}}",
             hint="İlk film geniş durur, diğerleri altında yan yana.",
             fields=[dict(name="perfume", label="Parfüm", **rel), FILE("video", "Film (mp4)"), IMG("poster", "Film kapağı"),
                     dict(name="portrait", label="Film dikey mi?", widget="boolean", default=False, required=False)]),
        IMG("lineup", "Deneme seti fotoğrafı"),
        S("tester_url", "Deneme seti satın alma bağlantısı"),
        IMG("sketch", "Atölye görseli (eskiz defteri)"),
        IMG("logo", "Logo"),
        FILE("audio", "Sitenin müziği (mp3)", hint="Boş bırakılırsa 'Ses' düğmesi görünmez."),
        S("email", "E-posta"),
        S("instagram", "Instagram adresi"),
        S("tiktok", "TikTok adresi"),
        S("site_url", "Sitenin adresi", hint="Örnek: https://hazarcanal.com/  Alan adı değişince burayı güncelleyin."),
        dict(name="noindex", label="Arama motorlarından gizle", widget="boolean", required=False,
             hint="Site asıl adresine taşınınca kapatın ki Google'da çıksın."),
    ]

    cfg = {
        # "GitHub ile giriş" düğmesi bir yardımcı servis ister; kurulana kadar yalnızca anahtarla giriş açık.
        "backend": {"name": "github", "repo": REPO, "branch": "main", "auth_methods": ["token"],
                    "commit_messages": {"create": "İçerik: {{collection}} “{{slug}}” eklendi",
                                        "update": "İçerik: {{collection}} “{{slug}}” güncellendi",
                                        "delete": "İçerik: {{collection}} “{{slug}}” silindi",
                                        "uploadMedia": "Medya: {{path}} yüklendi",
                                        "deleteMedia": "Medya: {{path}} silindi"}},
        "site_url": SET["site_url"],
        "media_folder": "site/media",
        "public_folder": "/media",
        "i18n": {"structure": "single_file", "locales": CODES, "default_locale": "tr"},
        "collections": [
            {"name": "perfumes", "label": "Parfümler", "label_singular": "Parfüm", "folder": "content/perfumes",
             "format": "json", "extension": "json", "create": True, "identifier_field": "name",
             "slug": "{{name}}", "summary": "{{name}} ({{kind}})", "sortable_fields": ["order", "name"],
             "i18n": True, "fields": perfume_fields,
             "description": "Her parfüm bir kayıt. Yeni parfüm eklemek için sağ üstteki düğmeyi kullanın. Türkçeyi doldurmanız yeterli; diğer diller boş kalırsa Türkçesi gösterilir."},
            {"name": "site", "label": "Site", "i18n": True, "files": [
                {"name": "texts", "label": "Site metinleri", "file": "content/site.json", "format": "json", "i18n": True, "fields": site_fields},
                {"name": "settings", "label": "Ayarlar", "file": "content/settings.json", "format": "json", "fields": settings_fields},
            ]},
        ],
    }
    d = os.path.join(OUT, "admin")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "config.yml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Bu dosya build.py tarafından üretilir; elle düzenlemeyin.\n")
        json.dump(cfg, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write('<!doctype html>\n<html lang="tr">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                '<meta name="robots" content="noindex">\n<title>Hazar Canal · Düzenleme</title>\n</head>\n<body>\n'
                '<script src="https://unpkg.com/@sveltia/cms/dist/sveltia-cms.js"></script>\n</body>\n</html>\n')


def main():
    global LANG, DIR, PRE
    if not P:
        raise SystemExit("content/perfumes klasöründe hiç parfüm yok.")
    for code, d in dict((c, d) for c, d, _, _ in LANGS).items():
        LANG, DIR, PRE = code, d, ("../" if d else "")
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
        # Silinen parfümlerin eski sayfaları kalmasın.
        keep = {p.slug + ".html" for p in P} | {"index.html", "test.html"}
        for f in glob.glob(os.path.join(OUT, d, "*.html")):
            if os.path.basename(f) not in keep:
                os.remove(f)
        home()
        for p in P:
            product(p)
        quiz()
    LANG, DIR, PRE = "tr", "", ""
    admin()
    print("Tamam:", ", ".join(CODES), "dilleri;", len(P), "parfüm;", len(P) + 2, "sayfa her biri")


if __name__ == "__main__":
    main()
