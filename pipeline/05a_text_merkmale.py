"""Stufe 5a: Text (Anfang) + regelbasierte Merkmale je heruntergeladener Datei. Kein LLM. Idempotent (Cache data/05_pruefung/text/<hash16>.txt)."""
import os, re, json, pandas as pd, pymupdf
from bs4 import BeautifulSoup
from concurrent.futures import ProcessPoolExecutor
D = "data/04_pdf"; T = "data/05_pruefung/text"
STAND = re.compile(r"(stand\s*[:\-]?\s*(\d{1,2}\.\s?\d{1,2}\.\s?\d{2,4}|\d{1,2}\.\s?\d{4}|[A-Za-zäÄ]+\s+\d{4}|(WS|SS|WiSe|SoSe)\s?\d{2,4}(/\d{2,4})?))|((WS|SS|WiSe|SoSe|Wintersemester|Sommersemester)\s?\d{4}(/\d{2,4})?)|(\bPO\s?\d{4}\b)|(Prüfungsordnung[^.\n]{0,60}\b(20[12]\d)\b)|(Fassung vom[^.\n]{0,25}20[12]\d)|(gültig ab[^.\n]{0,25}20[12]\d)|(Version\s?[\d.]+)", re.I)
def proc(row):
    f = row["file"]; out = {"file": f}; p = f"{D}/{f}"
    try:
        if f.endswith(".pdf"):
            d = pymupdf.open(p); n = d.page_count; txt = ""; kw = 0; npages = min(n, 80)
            for i in range(npages):
                t = d[i].get_text()
                if i < 6: txt += t + "\n"
                kw += len(re.findall(r"ECTS|Credits|Leistungspunkte|Lernergebnis|Qualifikationsziel|Kompetenz|Modulbeschreibung|Modulverantwortlich", t, re.I))
            out.update(seiten=n, kw_pro_seite=round(kw / max(npages, 1), 2), textlaenge_gesamt_80=sum(len(d[i].get_text()) for i in range(min(n, 3))))
            d.close()
        else:
            soup = BeautifulSoup(open(p, "rb").read(), "lxml")
            for s in soup(["script", "style", "nav", "footer"]): s.decompose()
            txt = re.sub(r"\n{3,}", "\n\n", soup.get_text("\n", strip=True)); n = 1
            out.update(seiten=1, kw_pro_seite=round(len(re.findall(r"ECTS|Credits|Leistungspunkte|Lernergebnis|Qualifikationsziel|Kompetenz|Modulbeschreibung", txt, re.I)) / max(len(txt) / 3000, 1), 2), textlaenge_gesamt_80=len(txt))
        txt = txt[:30000]; open(f"{T}/{f.rsplit('.',1)[0]}.txt", "w", encoding="utf-8").write(txt)
        st = [m.group(0).strip()[:50] for m in STAND.finditer(txt)][:8]
        out.update(stand_treffer=" | ".join(dict.fromkeys(st)), text_zeichen=len(txt))
    except Exception as e: out.update(fehler=type(e).__name__ + ":" + str(e)[:60])
    return out
if __name__ == "__main__":
    L = pd.read_csv(f"{D}/downloads.csv", dtype=str).fillna(""); L = L[(L.status.isin(["ok", "manuell_ok"])) & (L.file != "")].drop_duplicates("file")
    rows = L[["file"]].to_dict("records"); print(len(rows), "Dateien", flush=True)
    with ProcessPoolExecutor(max_workers=8) as ex: res = list(ex.map(proc, rows, chunksize=8))
    M = pd.DataFrame(res); M.to_csv("data/05_pruefung/merkmale_dateien.csv", index=False, encoding="utf-8-sig")
    print("Fehler:", M.get("fehler", pd.Series(dtype=str)).notna().sum(), "| leerer Text (<500 Zeichen):", (M.text_zeichen < 500).sum(), "| Stand-Treffer:", (M.stand_treffer.fillna("") != "").sum())
