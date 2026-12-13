"""Stufe 4: Download der als passend bewerteten Dokumente (ja; vielleicht nur Modulhandbuch/-katalog). Hoeflich: robots.txt, >=2 s je Host, UA mit Kontakt.
PDFs -> data/04_pdf/<hash16>.pdf, HTML-Schnappschuss -> <hash16>.html. Protokoll: data/04_pdf/downloads.csv (idempotent: bekannte URLs werden uebersprungen, Fehler werden nicht erneut versucht)."""
import csv, datetime, hashlib, json, os, threading, time, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import pandas as pd, requests, pymupdf
UA = "curriculum-verification-atlas/1.0 (academic research crawler; contact via project repository)"
OUT = "data/04_pdf"; LOG = f"{OUT}/downloads.csv"; MAXB = 150_000_000
FIELDS = ["url", "elias_ids", "dokumenttypen", "status", "http_status", "file", "sha256", "bytes", "content_type", "last_modified", "pdf_creation", "pdf_mod", "pdf_title", "pages", "final_url", "abrufdatum", "fehler"]
os.makedirs(OUT, exist_ok=True); lk = threading.Lock(); last = {}; robots = {}
def wait(h):
    with lk: t = max(0, last.get(h, 0) + 2.0 - time.time()); last[h] = time.time() + t
    time.sleep(t)
def allowed(url):
    p = urlparse(url); k = f"{p.scheme}://{p.netloc}"
    if k not in robots:
        rp = urllib.robotparser.RobotFileParser()
        try: wait(p.netloc); r = requests.get(k + "/robots.txt", headers={"User-Agent": UA}, timeout=15); rp.parse(r.text.splitlines() if r.ok else [])
        except Exception: rp.parse([])
        robots[k] = rp
    return robots[k].can_fetch(UA, url)
def fetch(item):
    url, ids, typen = item["url"], item["ids"], item["typen"]
    rec = dict.fromkeys(FIELDS, ""); rec.update(url=url, elias_ids=";".join(ids), dokumenttypen=";".join(typen), abrufdatum=datetime.date.today().isoformat())
    try:
        if not allowed(url): rec.update(status="robots_gesperrt"); return rec
        wait(urlparse(url).netloc)
        r = requests.get(url, headers={"User-Agent": UA}, timeout=60, stream=True, allow_redirects=True)
        rec.update(http_status=r.status_code, final_url=r.url, content_type=r.headers.get("content-type", ""), last_modified=r.headers.get("last-modified", ""))
        if r.status_code >= 400: rec.update(status="http_fehler"); return rec
        data = b""
        for ch in r.iter_content(1 << 20):
            data += ch
            if len(data) > MAXB: rec.update(status="zu_gross"); return rec
        sha = hashlib.sha256(data).hexdigest(); ispdf = data[:5] == b"%PDF-"
        ext = "pdf" if ispdf else ("html" if b"<" in data[:2000] else "bin"); fn = f"{sha[:16]}.{ext}"
        open(f"{OUT}/{fn}", "wb").write(data); rec.update(status="ok", file=fn, sha256=sha, bytes=len(data))
        if ispdf:
            try:
                d = pymupdf.open(stream=data, filetype="pdf"); m = d.metadata or {}
                rec.update(pages=d.page_count, pdf_creation=m.get("creationDate", ""), pdf_mod=m.get("modDate", ""), pdf_title=(m.get("title") or "")[:120]); d.close()
            except Exception as e: rec.update(fehler="pdf_unlesbar:" + str(e)[:60])
    except Exception as e: rec.update(status="fehler", fehler=type(e).__name__ + ":" + str(e)[:80])
    return rec
if __name__ == "__main__":
    rows = []
    for l in open("data/03_kandidaten/bewertung_gemma.jsonl", encoding="utf-8"):
        j = json.loads(l); rows += [dict(elias_id=j["elias_id"], **b) for b in j["bewertungen"]]
    B = pd.DataFrame(rows); B = B[B.url != ""]
    B = B[(B.passt == "ja") | ((B.passt == "vielleicht") & B.dokumenttyp.isin(["modulhandbuch", "modulkatalog_online"]))]
    items = [dict(url=u, ids=sorted(set(g.elias_id)), typen=sorted(set(g.dokumenttyp))) for u, g in B.groupby("url")]
    if len(__import__("sys").argv) > 1:  # optional: zusaetzliche Kandidaten aus CSV (url, elias_id, dokumenttyp), z. B. Ergebnis der Websuche
        X = pd.read_csv(__import__("sys").argv[1], dtype=str).fillna("")
        items += [dict(url=u, ids=sorted(set(g.elias_id)), typen=sorted(set(g.dokumenttyp))) for u, g in X.groupby("url")]
    done = set(pd.read_csv(LOG, dtype=str).url) if os.path.exists(LOG) else set()
    todo = [i for i in items if i["url"] not in done]; print(f"{len(items)} URLs, {len(todo)} offen", flush=True)
    new = not os.path.exists(LOG); n = 0; t0 = time.time()
    # je Host sequentiell (Pause), Hosts parallel
    byhost = {}
    for i in todo: byhost.setdefault(urlparse(i["url"]).netloc, []).append(i)
    f = open(LOG, "a", newline="", encoding="utf-8-sig"); w = csv.DictWriter(f, fieldnames=FIELDS)
    if new: w.writeheader()
    def run(host):
        global n
        for it in byhost[host]:
            rec = fetch(it)
            with lk:
                w.writerow(rec); f.flush(); n += 1
                if n % 50 == 0: print(f"{n}/{len(todo)} nach {time.time()-t0:.0f}s", flush=True)
    with ThreadPoolExecutor(max_workers=16) as ex: list(ex.map(run, byhost))
    print(f"fertig: {n} in {time.time()-t0:.0f}s", flush=True)
