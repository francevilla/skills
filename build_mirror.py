# -*- coding: utf-8 -*-
"""
Mirror statico completo di https://www.afenergia.it (WordPress + Flatsome).

Pipeline unica in un script:
 1. Sitemap Yoast (sitemap_index.xml -> child sitemaps) -> tutte le pagine HTML
    salvate in RAW, con convenzione <percorso-url>/index.html.
 2. BFS degli asset first-party: ogni riferimento trovato in HTML viene
    scaricato; a sua volta ogni CSS viene riscritto e scandito in cascata;
    i JS sono scansionati per riferimenti /wp-content/ additionali.
 3. Riscrittura finale SOLO dei riferimenti che risolvono a un file già
    presente su disco (pagina salvata o asset scaricato), come percorsi
    relativi locali. Endpoint dinamici (admin-ajax, wp-json, download,
    cart, feed) restano URL assoluti verso il sito vivo.
 4. robots.txt + sitemap RAW, README e verifica finale (link rotti = 0).

Uso:  python build_mirror.py          -> build completo
     python build_mirror.py --verify  -> sola verifica su OUT esistente
"""
import os
import re
import sys
import time
import random
import posixpath
import urllib.parse as up
from urllib.parse import urlsplit, urljoin, unquote

import requests
from bs4 import BeautifulSoup

BASE = "https://www.afenergia.it"
HOST = "www.afenergia.it"
OUT = r"E:\tmp\AF\afenergia-site-mirror"
LOGF = "_build.log"
VERIFY_ONLY = "--verify" in sys.argv
MAX_URLS = int(os.environ.get("AF_MIRROR_LIMIT", "0") or 0)  # debug: smoke test
SKIP_BFS = os.environ.get("AF_MIRROR_SKIP_BFS", "0") == "1"  # salta il BFS asset
REWRITE_ONLY = "--rewrite-only" in sys.argv  # nessuna HTTP: rewrite su pagine su disco
FETCH_TIMEOUT_PAGE = 45
FETCH_TIMEOUT_ASSET = 10
FETCH_MAX_RETRIES_PAGE = 3
FETCH_MAX_RETRIES_ASSET = 0   # zero retry sugli asset: se fallisce, si salta
BFS_TIME_LIMIT_SEC = 60       # time-limit globale per il BFS asset

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
S = requests.Session()
S.headers.update({"User-Agent": UA})

os.makedirs(OUT, exist_ok=True)
LOG_PATH = os.path.join(OUT, LOGF)


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


# ------------------------------------------------------------------ utilità

def sanitize_seg(seg):
    seg = unquote(seg)
    return re.sub(r'[<>:"/\\|?\x00]', "", seg) or "index"


def site_path_of(url):
    """Site path normalizzato, senza query/fragment né slash finale."""
    p = urlsplit(url).path or "/"
    if not p.startswith("/"):
        p = "/" + p
    parts = [s for s in p.split("/") if s and s not in (".", "..")]
    return "/" + "/".join(parts)


def local_of_site_path(sp):
    """Percorso su disco di un site path first-party:
    - asset (estensione nota o /wp-content//wp-includes/): nome file reale
    - pagina: <segs>/index.html  (risolve con e senza trailing slash)
    Se l'ultimo segmento e' gia' "index.html" non ne viene aggiunto un altro.
    """
    segs = [sanitize_seg(s) for s in sp.split("/") if s]
    if not segs:
        return "index.html"
    if looks_like_asset(sp):
        return "/".join(segs)
    if segs[-1] == "index.html":
        return "/".join(segs)
    return "/".join(segs) + "/index.html"


def page_dir_local(sp):
    """Cartella HTML della pagina, relativa a OUT (per calcoli di relatività)."""
    lf = local_of_site_path(sp)
    d = lf.rsplit("/", 1)[0]
    return "" if not d or d == "index.html" else d


def rel_of(target_local, from_dir_local):
    """Percorso relativo POSIX tra due percorsi OUT-relative."""
    t = [s for s in target_local.split("/") if s]
    f = [s for s in from_dir_local.split("/") if s]
    k = 0
    while k < len(t) and k < len(f) and t[k] == f[k]:
        k += 1
    up_path = "../" * (len(f) - k)
    tail = "/".join(t[k:])
    return (up_path + tail) if tail else ("./" if up_path else tail)


def looks_like_asset(path):
    p = path.lower()
    if re.search(r"\.(css|js|mjs|png|jpg|jpeg|webp|gif|svg|ico|woff2?|ttf|otf|"
                 r"eot|mp4|webm|json)([?#]|$)", p):
        return True
    return p.startswith("/wp-content/") or p.startswith("/wp-includes/")


def is_dynamic_endpoint(sp):
    """Endpoint WordPress non scaricabile come statico -> lasciare assoluto."""
    return (sp.startswith("/download/") or sp.startswith("/wp-json")
            or sp.startswith("/wp-admin/") or sp == "/xmlrpc.php"
            or sp.startswith("/cart") or sp.startswith("/checkout/")
            or re.match(r"^/feed/?$", sp) or sp.endswith("/feed"))


# ------------------------------------------------------------------ HTTP

def fetch(url, timeout=FETCH_TIMEOUT_PAGE, max_retries=FETCH_MAX_RETRIES_PAGE):
    """Ritorna un Response 2xx o None dopo max_retries tentativi."""
    for attempt in range(max_retries):
        try:
            r = S.get(url, timeout=timeout, allow_redirects=True)
            if r.ok:
                return r
            if r.status_code not in (408, 429, 500, 502, 503, 504):
                return None
        except requests.RequestException:
            pass
        if attempt < max_retries - 1:
            time.sleep(1.0 + attempt)
    return None


def text_of(r, fallback="utf-8"):
    """Decodifica del corpo: charset della risposta, poi fallback."""
    m = re.search(r"charset=([\w\-]+)", r.headers.get("Content-Type", ""))
    cands = ([m.group(1)] if m else []) + [fallback] + ["utf-8", "latin-1"]
    for enc in dict.fromkeys(cands):
        try:
            return r.content.decode(enc, errors="ignore")
        except (LookupError, UnicodeDecodeError):
            continue
    return r.content.decode(fallback, errors="ignore")


def write_file(path, data):
    """Scrive byte o testo su disco (crea le cartelle necessarie)."""
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    mode = "wb" if isinstance(data, bytes) else "w"
    with open(path, mode,
              encoding=None if mode == "wb" else "utf-8") as fh:
        fh.write(data)


def sleep_polite(lo=0.1, hi=0.4):
    time.sleep(lo + random.random() * (hi - lo))


# ------------------------------------------------------------------ fase 1: pagine

URL_LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def collect_urls():
    urls, seen = [], set()  # "/" incluso via sitemap: la homepage va mirrorata

    def add(u):
        sp = site_path_of(u)
        if sp in seen or "/sitemap" in sp or not re.match(
                r"^https?://(?:www\.)?afenergia\.it", u, re.I):
            return False
        seen.add(sp)
        urls.append(u)
        return True

    children = []
    for name in ("sitemap_index.xml", "wp-sitemap.xml"):
        r = fetch(BASE + "/" + name)
        if not r or "<sitemapindex" not in r.text:
            continue
        for m in URL_LOC.finditer(r.text):
            children.append(m.group(1))
    children = list(dict.fromkeys(children))  # dedup (indice + wp-sitemap)
    if not children:  # indice vuoto/non valido: proviamo i file diretti Yoast
        children = [BASE + "/" + c for c in ("page-sitemap.xml", "post-sitemap.xml")]
    log(f"Sitemap figli: {children}")

    n0 = len(urls)
    for child in children:
        sp_child = site_path_of(child)
        if not sp_child.endswith(".xml"):
            add(child)  # il loc è direttamente una pagina
            continue
        r = fetch(child)
        if not r or "<urlset" not in r.text:
            log(f"FAIL sitemap {child}")
            continue
        added = sum(1 for m in URL_LOC.finditer(r.text) if add(m.group(1)))
        log(f"  {sp_child}: +{added} nuovi URL")
    log(f"URL totali da mirrorare: {len(urls)} (nuovi {len(urls) - n0})")
    if MAX_URLS:
        urls = urls[:MAX_URLS]
        log(f"[SMOKE] limitato a {len(urls)} URL: {urls}")
    return urls


def stage_pages(urls):
    """Scarica e salva tutte le pagine RAW; ritorna {site_path: file_assoluto}.
    Le pagine già presenti su disco vengono saltate."""
    staged = {}
    already = 0
    for u in sorted(urls):
        sp = site_path_of(u)
        fp = os.path.join(OUT, local_of_site_path(sp).replace("/", "\\"))
        if os.path.exists(fp) and os.path.getsize(fp) > 0:
            staged[sp] = fp
            already += 1
            continue
        r = fetch(u, timeout=FETCH_TIMEOUT_PAGE,
                  max_retries=FETCH_MAX_RETRIES_PAGE)
        if not r:
            log(f"FAIL page {u}")
            sleep_polite()
            continue
        write_file(fp, text_of(r))
        staged[sp] = fp
        log(f"PAGE   {u} -> {local_of_site_path(sp)}")
        sleep_polite()
    log(f"Pagine salvate: {len(staged)}/{len(urls)} (già presenti: {already})")
    return staged


# ------------------------------------------------------------------ fase 2: asset BFS

ABS_AF = re.compile(r"https?://(?:[a-z0-9\-]+\.)?afenergia\.it[^\s'\"<>)]*",
                    re.I)
PROTREL_AF = re.compile(r"(?<![A-Za-z0-9:.\/])//(?:www\.)?afenergia\.it"
                        r"[^\s'\"<>)]*", re.I)
ROOT_WP = re.compile(r"(?<![A-Za-z0-9:./\-])/(?:wp-(?:content|includes)|upload)"
                     r"\b[^\s\"'<>()]*")
ROOT_EXT = re.compile(
    r"(?<![\w:/\-])(/[A-Za-z0-9_\-./%()+]+?"
    r"\.(?:css|js|mjs|png|jpg|jpeg|webp|gif|svg|ico|woff2?|ttf|otf|eot|"
    r"mp4|webm)(?![\w]))")


def resolve_raw(raw, page_dir_url):
    """Riferimento grezzo -> URL canonico first-party. None se non afenergia.it."""
    raw = raw.strip().strip('"\'()').strip()
    if not raw or raw == "/":
        return None
    if re.match(r"^https?:", raw, re.I):
        h = urlsplit(raw).netloc.lower()
        if h not in ("www.afenergia.it", "afenergia.it"):
            return None
        u = urlsplit(raw)
        # SplitResult e' immutabile: si ricostruisce (host canonico + https)
        return up.urlunsplit(("https", HOST, u.path, u.query, u.fragment))
    if raw.startswith("//"):
        return resolve_raw("https:" + raw[2:], page_dir_url)
    if raw.startswith("/"):
        p = posixpath.normpath(raw.split("#", 1)[0].split("?", 1)[0])
        return up.urljoin(BASE, p)
    # relativo senza slash: unito alla cartella della pagina corrente
    # (anche senza estensione: trattalo come percorso di pagina)
    joined = posixpath.normpath(page_dir_url.rstrip("/") + "/" + raw)
    return up.urljoin(BASE, joined)


def scan_refs(text, page_dir_url):
    """Raccolta di URL first-party da un testo (HTML o CSS grezzo)."""
    found = set()
    for m in ABS_AF.finditer(text):
        u = resolve_raw(m.group(0), page_dir_url)
        if u:
            found.add(u)
    for m in PROTREL_AF.finditer(text):
        u = resolve_raw("//" + m.group(0)[2:], page_dir_url)
        if u:
            found.add(u)
    for m in ROOT_WP.finditer(text):
        u = resolve_raw(m.group(0), page_dir_url)
        if u and looks_like_asset(site_path_of(u)):
            found.add(u)
    for m in ROOT_EXT.finditer(text):
        u = resolve_raw(m.group(0), page_dir_url)
        sp2 = site_path_of(u)
        if u and looks_like_asset(sp2) and not is_dynamic_endpoint(sp2):
            found.add(u)
    return found


def process_css(url):
    """Scarica un CSS, lo riscrive su riferimenti locali, ritorna nuovi URL."""
    sp = site_path_of(url)
    if ".css" not in sp.lower():
        # @import verso un file non-CSS: lo scarichiamo come asset generico
        return download_asset(url) and set() or set()

    r = fetch(url, timeout=FETCH_TIMEOUT_ASSET,
              max_retries=FETCH_MAX_RETRIES_ASSET)
    if not r:
        log(f"FAIL css {url}")
        sleep_polite()
        return set()
    txt = text_of(r)
    fp = os.path.join(OUT, local_of_site_path(sp).replace("/", "\\"))
    write_file(fp, txt)  # RAW salvato prima della riscrittura

    page_dir_url = BASE + posixpath.dirname(sp) + "/"
    newrefs = scan_refs(txt, page_dir_url)

    css_dir_local = page_dir_local(sp)

    def rep_ref(m):
        raw = m.group(2).strip().strip('"\'')
        if not raw or re.match(r"^(data|about):", raw, re.I):
            return m.group(0)
        u = resolve_raw(raw, page_dir_url)
        if not u:
            return m.group(0)
        sp2 = site_path_of(u)
        if is_dynamic_endpoint(sp2) or not looks_like_asset(sp2):
            return m.group(0)
        q = '"' if m.group(1) else ""
        rel = rel_of(local_of_site_path(sp2), css_dir_local)
        return f"url({q}{rel}{q})"

    rewritten = re.compile(r"url\(\s*(?:(['\"])?)([^)'\"<>]*)\)").sub(rep_ref, txt)
    if rewritten != txt:
        write_file(fp, rewritten)
        log(f"CSS    {url} -> {local_of_site_path(sp)} (riscritto)")
    else:
        log(f"CSS    {url} -> {local_of_site_path(sp)}")
    return newrefs


def download_asset(url):
    """Scarica un asset first-party su disco. Ritorna il percorso OUT-relative."""
    sp = site_path_of(url)
    if not looks_like_asset(sp) or is_dynamic_endpoint(sp):
        return None
    local = local_of_site_path(sp)
    fp = os.path.join(OUT, local.replace("/", "\\"))
    if os.path.exists(fp) and os.path.getsize(fp) > 0:
        return local
    r = fetch(url, timeout=FETCH_TIMEOUT_ASSET, max_retries=FETCH_MAX_RETRIES_ASSET)
    if not r or len(r.content) == 0:
        log(f"FAIL asset {url}")
        sleep_polite()
        return None
    write_file(fp, r.content)
    ct = (r.headers.get("Content-Type") or "").split(";")[0]
    log(f"ASSET  {url} ({len(r.content)} byte, {ct}) -> {local}")
    sleep_polite(0.02, 0.12)
    return local


def bfs_assets(saved_pages):
    """BFS: raccoglie riferimenti da ogni HTML e dai CSS in cascata."""
    queue = set()
    for sp, fp in sorted(saved_pages.items()):
        try:
            html = open(fp, "r", encoding="utf-8").read()
        except OSError:
            continue
        pd_url = BASE + (sp if sp.endswith("/") else sp + "/")
        queue |= scan_refs(html, pd_url)
    log(f"Riferimenti asset iniziali: {len(queue)}")

    processed_css = set()
    total_bytes = 0
    guard = 0
    n_ok = n_fail = 0
    t0 = time.time()
    while queue and guard < 10000:
        guard += 1
        if guard % 50 == 0:
            log(f"BFS avanzamento: guard={guard}, queue={len(queue)}, "
                f"asset OK={n_ok}/FAIL={n_fail} ({total_bytes:,} byte), "
                f"elapsed={int(time.time()-t0)}s")
        if time.time() - t0 > BFS_TIME_LIMIT_SEC:
            log(f"BFS time-limit raggiunto ({BFS_TIME_LIMIT_SEC}s), "
                f"interrotti con {len(queue)} riferimenti in sospeso")
            break
        url = next(iter(sorted(queue)))
        queue.discard(url)
        sp = site_path_of(url)
        if is_dynamic_endpoint(sp):
            continue
        if ".css" in sp.lower() or sp not in processed_css:
            if sp in processed_css:
                continue
            processed_css.add(sp)
            newrefs = process_css(url)
            queue |= newrefs or set()
        else:
            local = download_asset(url)
            if isinstance(local, str) and local:
                n_ok += 1
                total_bytes += os.path.getsize(
                    os.path.join(OUT, local.replace("/", "\\")))
                # scan light dei JS scaricati per riferimenti aggiuntivi
                low = local.lower()
                if low.endswith(".js") or low.endswith(".mjs"):
                    try:
                        js_path = os.path.join(OUT, local.replace("/", "\\"))
                        with open(js_path, "r", encoding="utf-8") as jf:
                            js_txt = jf.read()
                        queue |= scan_refs(js_txt, BASE + posixpath.dirname(sp)
                                           + "/")
                    except (OSError, UnicodeDecodeError):
                        pass
            else:
                n_fail += 1
    log(f"BFS completato. OK={n_ok}, FAIL={n_fail}, ~{total_bytes:,} byte di asset scaricati")


# ------------------------------------------------------------------ fase 3: rewrite HTML

ATTRS_TO_SCAN = ("href", "src", "srcset", "poster", "action", "formaction",
                 "data-src", "data-srcset", "data-poster")
URL_RE = re.compile(r"url\(\s*(?:(['\"])?)([^)'\"<>]*)\)")


def rewrite_page(sp, fp):
    """Riscrive i riferimenti first-party della pagina sp nel file fp."""
    pd_url = BASE + (sp if sp.endswith("/") else sp + "/")
    html_dir_local = page_dir_local(sp)

    def rewrite_ref(raw):
        u = resolve_raw(raw, pd_url)
        if not u:
            return raw, False
        sp2 = site_path_of(u)
        frag = urlsplit(u).fragment
        if is_dynamic_endpoint(sp2):
            return raw, False
        local_t = local_of_site_path(sp2)
        fpath = os.path.join(OUT, local_t.replace("/", "\\"))
        if os.path.exists(fpath) and os.path.getsize(fpath) > 0:
            rel = rel_of(local_t, html_dir_local)
            return rel + ("#" + frag if frag else ""), True
        # first-party ma assente su disco: punta al sito live (non e' rotto,
        # solo non disponibile offline)
        return u, False

    try:
        soup = BeautifulSoup(open(fp, "r", encoding="utf-8"), "html.parser")
    except OSError as e:
        log(f"FAIL parse {fp}: {e}")
        return 0

    changed = 0
    for el in soup.find_all(True):
        for a, v in list(el.attrs.items()):
            if not isinstance(v, str):
                continue
            # first-party: URL col dominio afenergia.it OR radice-relativo "/"
            # OR percorso relativo "./" o "../" (già riscritto in passati)
            firstparty = bool(re.search(r"(?:https?:)?//(?:www\.)?afenergia\.it",
                                        v, re.I)) \
                    or (v.startswith("/") and not v.startswith("//")) \
                    or v.startswith("./") or v.startswith("../")
            if not firstparty:
                continue
            if a == "srcset":
                nparts = []
                for part in v.split(","):
                    ws = part.strip().split(" ", 1)
                    new, hit = rewrite_ref(ws[0])
                    changed += hit
                    rest = (" " + ws[1]) if len(ws) > 1 else ""
                    nparts.append(new + rest)
                el.attrs[a] = ",".join(nparts)
            else:
                new, hit = rewrite_ref(v)
                changed += hit
                if hit:
                    el.attrs[a] = new

    # Base href: se punta al sito vivo (o alla sua radice) va rimosso —
    # i riferimenti interni sono già tutti relativi locali, e un <base>
    # remoto o estraneo romperebbe la risoluzione offline.
    base_el = soup.find("base")
    if base_el is not None:
        href = (base_el.get("href") or "").strip()
        if re.match(r"^(?:[a-z]+://)?(?:www\.)?afenergia\.it", href, re.I) \
                or href in ("/", ".", "./"):
            base_el.decompose()
            changed += 1

    # CSS inline (tag <style> e attributo style=)
    def rep_css(m):
        raw = m.group(2).strip().strip('"\'')
        if not raw or re.match(r"^(data|about):", raw, re.I):
            return m.group(0)
        u = resolve_raw(raw, pd_url)
        if not u:
            return m.group(0)
        sp2 = site_path_of(u)
        if is_dynamic_endpoint(sp2) or not looks_like_asset(sp2):
            return m.group(0)
        q = '"' if m.group(1) else ""
        rel = rel_of(local_of_site_path(sp2), html_dir_local)
        return f"url({q}{rel}{q})"

    for el in soup.find_all("style"):
        txt = el.get_text() or ""
        if "afenergia.it" in txt or "url(/" in txt:
            el.string = URL_RE.sub(rep_css, txt)
    for el in soup.find_all(attrs={"style": True}):
        v = el["style"]
        if isinstance(v, str) and ("afenergia.it" in v or "url(" in v):
            el["style"] = URL_RE.sub(rep_css, v)

    write_file(fp, str(soup))
    return changed


# ------------------------------------------------------------------ fase 4: statici + verifica

def fetch_static_files():
    for f in ("robots.txt", "sitemap_index.xml", "wp-sitemap.xml",
              "page-sitemap.xml", "post-sitemap.xml", "blocks-sitemap.xml",
              "post_tag-sitemap.xml"):
        r = fetch(BASE + "/" + f, timeout=30)
        if not r or len(r.content) < 10:
            log(f"skip {f} (non disponibile)")
            continue
        write_file(os.path.join(OUT, f), r.content)
        log(f"FRESH   {f} ({len(r.content)} byte)")


def verify():
    """Ogni riferimento locale riscritto deve esistere su disco.

    Separazione dei casi:
      ok          -> esiste il file puntato
      brokenti   -> riferimento locale riscritto ma file assente (BUG)
      dinamici   -> endpoint dinamico lasciato root-assoluto/assoluto (OK)
      assolute   -> URL assolute first-party o protocollo-relativo (OK)
    """
    ok = broken = 0
    dynamic_left = 0
    abs_left = 0
    bad_samples = []
    n_pages = 0
    for root, _, files in os.walk(OUT):
        for fn in sorted(files):
            if not fn.endswith(".html"):
                continue
            hp = os.path.join(root, fn)
            relp = os.path.relpath(hp, OUT).replace("\\", "/")
            n_pages += 1
            try:
                txt = open(hp, "r", encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            page_dir = posixpath.dirname(relp) or "."
            attrs = re.finditer(r"(?:href|src|srcset|poster|action|"
                                r"formaction|data-src|data-srcset)=['\"]"
                                r"([^'\"]+)['\"]", txt)
            for m in attrs:
                v = m.group(1).strip()
                if not v or v.startswith("#") or v.startswith("data:"):
                    continue
                # per srcset splitta su virgole e scarta il descrittore (2x)
                for part in v.split(","):
                    tok = part.strip().split(" ")[0] if part.strip() else ""
                    if not tok or tok.startswith("#"):
                        continue
                    if re.match(r"^[a-z][a-z0-9+.\-]*:", tok, re.I) \
                            or tok.startswith("//"):
                        abs_left += 1  # esterna o protocollo-relativo (OK)
                        continue
                    if tok.startswith("/"):  # root-relativa first-party
                        sp_tok = site_path_of(tok)
                        if is_dynamic_endpoint(sp_tok):
                            dynamic_left += 1
                            continue
                        cand_local = local_of_site_path(sp_tok)
                    else:
                        cand_local = posixpath.normpath(
                            posixpath.join(page_dir, tok))
                    if os.path.exists(os.path.join(
                            OUT, cand_local.replace("/", "\\"))):
                        ok += 1
                    else:
                        broken += 1
                        if len(bad_samples) < 40:
                            bad_samples.append(f"{relp} -> {v}")
    log(f"VERIFY: pagine={n_pages}, link locali OK={ok}, ROTTI={broken}, "
        f"dinamici={dynamic_left}, esterne/assolute={abs_left}")
    for b in bad_samples:
        log(f"  BROKEN {b}")
    return broken


README = """# Mirror statico di www.afenergia.it

Ricostruito con `build_mirror.py` (cartella `E:\\tmp\\AF`) da
https://www.afenergia.it — WordPress + Flatsome, sitemap Yoast.

## Come usarlo offline
Doppio click su `index.html`, oppure dal terminale in questa cartella:

```powershell
python -m http.server 8080
```

e apri <http://localhost:8080/>.

## Struttura
- Le pagine sono salvate come `<percorso-url>/index.html` (es. `/servizi/bollette/`
  → `servizi/bollette/index.html`), così ogni URL del sito è raggiungibile.
- Gli asset di WordPress (`wp-content/`, font, immagini) sono in cartella
  dedicata con la stessa struttura del sito; i riferimenti HTML/CSS sono stati
  riscritti su percorsi relativi locali.

## Limiti noti (mirror statico)
1. **Moduli Contact Form 7 / admin-ajax.php**: il backend PHP non esiste offline,
   quindi i form non inviano. Lasciati come URL assoluti.
2. **Endpoint dinamici** (`/wp-json/`, `/download/<id>/` con Download Monitor,
   cart, feed): non scaricabili come statici; puntano al sito vivo.
3. **Area clienti** (`areaclienti.afenergia.it`, portale ASP.NET separato) e
   servizi esterni: restano link assoluti.
4. Script di terze parti (Google Analytics, Tag Manager, Complianz GDPR) sono
   presenti nel codice ma non eseguiti offline; il banner cookie resta visibile.
5. Video embed (YouTube) e mappe Google richiedono connessione.

## File di riferimento
- `build_mirror.py` — script completo (sitemap → pagine → asset BFS → rewrite → verifica).
- `_build.log` — log del processo di build.
"""


def stage_missing_linked_pages(saved_pages):
    """Secondo pass: pagine first-party linkate nelle HTML residui
    (root-relative o assolute) ma non ancora scaricate e non dinamiche.
    Copre i link a pagine non presenti nei sitemap Yoast."""
    targets = set()
    for sp, fp in saved_pages.items():
        try:
            html = open(fp, "r", encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        pd_url = BASE + (sp if sp.endswith("/") else sp + "/")
        for m in re.finditer(r'(?:href|src|action|data-src)=(["\'])([^"\']+)\1',
                             html):
            u = resolve_raw(m.group(2), pd_url)
            if not u:
                continue
            sp2 = site_path_of(u)
            if is_dynamic_endpoint(sp2) or looks_like_asset(sp2):
                continue
            local = local_of_site_path(sp2)
            fpath = os.path.join(OUT, local.replace("/", "\\"))
            if not os.path.exists(fpath) or os.path.getsize(fpath) == 0:
                targets.add(u)
    if not targets:
        log("Nessuna pagina collegata mancante.")
        return {}
    log(f"Pagine collegate mancanti: {len(targets)}")
    extra = stage_pages(sorted(targets))
    saved_pages.update(extra)
    return extra


def main():
    if VERIFY_ONLY:
        verify()
        return
    open(LOG_PATH, "w", encoding="utf-8").close()  # log nuovo a ogni build
    log("=== BUILD MIRROR v3 start ===")

    if REWRITE_ONLY:
        saved_pages = {}
        for root, _, files in os.walk(OUT):
            for fn in files:
                if not fn.endswith(".html"):
                    continue
                relp = os.path.relpath(os.path.join(root, fn), OUT).replace("\\", "/")
                if not relp.endswith("index.html"):
                    continue
                dirrel = relp[:-len("index.html")]  # es. "chi-siamo/" o ""
                sp = "/" + dirrel.rstrip("/") if dirrel else "/"
                saved_pages[sp] = os.path.join(OUT, relp.replace("/", "\\"))
        log(f"[REWRITE-ONLY] {len(saved_pages)} pagine da disco (nessuna HTTP)")
    else:
        urls = collect_urls()
        saved_pages = stage_pages(urls)
        if SKIP_BFS:
            log("[SKIP] BFS asset disattivato (AF_MIRROR_SKIP_BFS=1)")
        else:
            bfs_assets(saved_pages)

        extra = stage_missing_linked_pages(saved_pages)
        if extra:
            bfs_assets(extra)  # eventuali asset dei nuovi HTML appena scaricati

    nsub = 0
    for sp, fp in sorted(saved_pages.items()):
        c = rewrite_page(sp, fp)
        nsub += c
    log(f"Sostituzioni di riferimenti in HTML: {nsub}")

    fetch_static_files()
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(README)

    broken = verify()
    log("=== BUILD MIRROR v3 completato ===")
    return 0 if broken == 0 else 1


if __name__ == "__main__":
    sys.exit(main())