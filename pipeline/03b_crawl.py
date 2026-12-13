"""Stufe 3b: hoeflicher, priorisierter Crawl einer Hochschul-Domain. Sammelt Links auf Modulhandbuecher/-kataloge/POs/Studienverlaufsplaene.
Beachtet robots.txt, >=2 s Pause je Host, Seitenlimit. Laedt KEINE PDFs (das ist Stufe 4). Idempotent: Ergebnis je Hochschule in data/03_kandidaten/crawl/<domain>.csv
Aufruf: python scripts/03b_crawl.py domain1 domain2 ...   (parallel je Domain, Pause gilt je Host)"""
import csv, datetime, heapq, os, re, sys, time, threading, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse, urldefrag
import requests
from bs4 import BeautifulSoup
UA = "curriculum-verification-atlas/1.0 (academic research crawler; contact via project repository)"
PAUSE, MAXPAGES, MAXSEC = 2.0, int(os.environ.get("CRAWL_MAXPAGES", "400")), 1500
DOC = re.compile(r"modulhandb|modulkatalog|modulbeschreib|modulübersicht|modulubersicht|modul-?handbuch|studienverlauf|studienplan|curriculum|prüfungsordnung|pruefungsordnung|studien-?\s?und-?\s?prüfungsordnung|\bspo\b|\bpo\b|studienordnung|lernergebnis|moduldatenbank|modulbeschr|vorlesungsverzeichnis", re.I)
TOPIC = re.compile(r"bauingenieur|bauwesen|civil|konstruktiver|ingenieurbau|baubetrieb|bau-?management|umweltingenieur|wasser|verkehr|infrastruktur|geotechnik|bau- und|bau,|baubetrieb", re.I)
NAVI = re.compile(r"studium|studieren|studiengang|studienangebot|bachelor|master|fakult|fachbereich|lehre|abschluss|bau", re.I)
SKIP = re.compile(r"\.(jpg|jpeg|png|gif|svg|zip|docx?|xlsx?|pptx?|mp4|css|js|ics)(\?|$)|login|kalender|calendar|/news|/presse|/aktuelles|/veranstaltung|/event|webmail|shibboleth|/jobs|/karriere|impressum|datenschutz|/en/|\?lang=en", re.I)
EXCL = re.compile(r"zulassung|zugangs|hochschulzugang|immatrikul|einschreib|gebühren|beitragssatzung|promotion|habilitation|berufung|grundordnung|studienbeitrag|eignungsfeststellung|auswahlordnung|ordnung für die", re.I)
SEEDS = {}
try:
    import pandas as _pd
    for _, r in _pd.read_csv("data/01_rahmen/hochschulen_fachvertretungen.csv", dtype=str).iterrows():
        if isinstance(r.link, str) and r.link.startswith("http"): SEEDS.setdefault(".".join(urlparse(r.link).netloc.split(".")[-2:]), []).append(r.link)
except Exception: pass
last = {}; lk = threading.Lock(); robots = {}
def reg(host): return ".".join(host.split(".")[-2:])
def wait(host):
    with lk:
        t = max(0, last.get(host, 0) + PAUSE - time.time()); last[host] = time.time() + t
    time.sleep(t)
def allowed(url):
    h = urlparse(url); k = h.scheme + "://" + h.netloc
    if k not in robots:
        rp = urllib.robotparser.RobotFileParser(); rp.set_url(k + "/robots.txt")
        try:
            wait(h.netloc); r = requests.get(k + "/robots.txt", headers={"User-Agent": UA}, timeout=15)
            rp.parse(r.text.splitlines() if r.ok else [])
        except Exception: rp.parse([])
        robots[k] = rp
    return robots[k].can_fetch(UA, url)
def score(url, text):
    s = 0; t = (url + " " + text)
    if DOC.search(t): s += 6
    if TOPIC.search(t): s += 4
    if NAVI.search(t): s += 2
    return s
def crawl(domain):
    try: _crawl(domain)
    except Exception as e: print(domain, 'ABGEBROCHEN:', type(e).__name__, str(e)[:80], flush=True)
def _crawl(domain):
    out = f"data/03_kandidaten/crawl/{domain}.csv"
    if os.path.exists(out): print(domain, "bereits erledigt"); return
    base = reg(domain); start = f"https://www.{domain}/" if not domain.startswith("www.") else f"https://{domain}/"
    ses = requests.Session(); ses.headers["User-Agent"] = UA
    for cand in (f"https://{domain}/", f"https://www.{domain}/"):
        try:
            r0 = ses.get(cand, timeout=25, allow_redirects=True)
            if r0.status_code < 400: start = r0.url; base = reg(urlparse(start).netloc); break
        except Exception: continue
    q = [(0, 0, start)]; seen = {start}
    for i, sd in enumerate(SEEDS.get(base, [])): q.append((-12, -1 - i, sd)); seen.add(sd)
    heapq.heapify(q); found = {}; pages = 0; t0 = time.time(); cnt = 0; fails = 0
    while q and pages < MAXPAGES and time.time() - t0 < MAXSEC:
        _, _, url = heapq.heappop(q)
        if not allowed(url): continue
        host = urlparse(url).netloc; wait(host)
        try:
            r = ses.get(url, timeout=20)
            if "html" not in r.headers.get("content-type", "") or len(r.content) > 10_000_000: continue
        except Exception: fails += 1; continue
        pages += 1
        soup = BeautifulSoup(r.content, "lxml"); title = (soup.title.get_text(" ", strip=True) if soup.title else "")[:120]
        for a in soup.find_all("a", href=True):
            try: u = urldefrag(urljoin(r.url, a["href"].strip()))[0]; p = urlparse(u)
            except ValueError: continue
            if p.scheme not in ("http", "https") or reg(p.netloc) != base: continue
            text = a.get_text(" ", strip=True)[:150]
            isdoc = u.lower().split("?")[0].endswith(".pdf") or DOC.search(u + " " + text)
            if isdoc and u not in found and (DOC.search(u + " " + text)):
                found[u] = dict(url=u, typ="pdf" if u.lower().split("?")[0].endswith(".pdf") else "html", anchor=text, quelle_seite=r.url, seitentitel=title,
                                topic=bool(TOPIC.search(u + " " + text + " " + title)), rauschen=bool(EXCL.search(u + " " + text)), abrufdatum=datetime.date.today().isoformat())
            if u in seen or SKIP.search(u) or len(u) > 250 or u.lower().split("?")[0].endswith(".pdf"): continue
            seen.add(u); cnt += 1
            sc = score(u, text + " " + title)
            heapq.heappush(q, (-sc, cnt, u))
    os.makedirs("data/03_kandidaten/crawl", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["url", "typ", "anchor", "quelle_seite", "seitentitel", "topic", "rauschen", "abrufdatum"]); w.writeheader(); w.writerows(found.values())
    print(f"{domain}: {pages} Seiten, {fails} Fehler, {len(found)} Dokument-Links ({sum(1 for v in found.values() if v['topic'])} mit Bau-Bezug), {time.time()-t0:.0f}s", flush=True)
def pd_domains():
    import pandas as pd
    d = pd.read_csv("data/03_kandidaten/hochschul_domains.csv", dtype=str).domain.dropna()
    return [x for x in dict.fromkeys(d) if x]
if __name__ == "__main__":
    doms = sys.argv[1:] or [d for d in pd_domains()]
    with ThreadPoolExecutor(max_workers=10) as ex: list(ex.map(crawl, doms))
