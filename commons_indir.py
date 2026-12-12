"""Commons'tan 'kullanılabilir' dosyaları en yüksek çözünürlükle indirir, kaynaklar.csv yazar.
Kullanım: python -I commons_indir.py <bolum_klasoru>
"""
import csv, hashlib, json, re, sys, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

BASE = Path(sys.argv[1])
OUT = BASE / "kaynaklar"
OUT.mkdir(exist_ok=True)
UA = "VideoAtolyesiResearch/1.0 (personal research script; python-urllib)"
API = "https://commons.wikimedia.org/w/api.php"

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

def slug(name, n=48):
    stem = Path(name).stem.translate(TR)
    stem = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", stem).strip("-").lower()
    s = re.sub(r"^(ted-)?kaczynski-?s?-?", "", s) or s
    return s[:n].strip("-")

import urllib.error

def get(url, tries=8):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if i == tries - 1:
                raise
            wait = 30 * (i + 1)
            if e.code == 429:
                ra = e.headers.get("Retry-After")
                wait = max(wait, int(ra) if ra and ra.isdigit() else 0, 60)
            print(f"  bekle {wait}s ({e.code})", flush=True)
            time.sleep(wait)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(10 * (i + 1))

rows = [r for r in csv.DictReader(open(BASE / "commons-tum-dosyalar.csv", encoding="utf-8-sig"))
        if r["durum"] == "kullanılabilir"]
print("indirilecek:", len(rows))

# Commons API ile orijinal URL, boyut, sha1
info = {}
titles = ["File:" + r["dosya"] for r in rows]
for i in range(0, len(titles), 50):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo",
                                "iiprop": "url|size|sha1|mime", "titles": "|".join(titles[i:i+50])})
    d = json.loads(get(f"{API}?{q}"))
    norm = {n["to"]: n["from"] for n in d["query"].get("normalized", [])}
    for p in d["query"]["pages"].values():
        t = norm.get(p["title"], p["title"])
        if "imageinfo" in p:
            info[t] = p["imageinfo"][0]
        else:
            print("BULUNAMADI:", t)

seq = {}
out_rows = []
for r in rows:
    t = "File:" + r["dosya"]
    ii = info.get(t) or info.get(t.replace("_", " "))
    bolum_no = r["bolum"].split()[0]
    seq[bolum_no] = seq.get(bolum_no, 0) + 1
    rec = {"yerel_dosya": "", "bolum": r["bolum"], "commons_dosya": r["dosya"], "link": r["link"],
           "kurum": r["kurum"], "lisans": r["lisans"], "atif": r["atif"], "cozunurluk": "",
           "boyut_kb": "", "durum": "", "not": r["not_"], "aciklama": r["aciklama"]}
    if not ii:
        rec["durum"] = "HATA: Commons'ta bulunamadı"
        out_rows.append(rec); continue
    ext = Path(urllib.parse.urlparse(ii["url"]).path).suffix.lower().replace(".jpeg", ".jpg")
    name = f"b{bolum_no}-{seq[bolum_no]:03d}-{slug(r['dosya'])}{ext}"
    dest = OUT / name
    rec["yerel_dosya"] = name
    rec["cozunurluk"] = f"{ii['width']}x{ii['height']}"
    try:
        if dest.exists() and hashlib.sha1(dest.read_bytes()).hexdigest() == ii["sha1"]:
            data = dest.read_bytes()
        else:
            data = get(ii["url"])
            if hashlib.sha1(data).hexdigest() != ii["sha1"]:
                raise ValueError("sha1 uyuşmadı")
            dest.write_bytes(data)
            time.sleep(4)
        rec["boyut_kb"] = round(len(data) / 1024)
        rec["durum"] = "indirildi"
        print("ok", name, flush=True)
    except Exception as e:
        rec["durum"] = f"HATA: {e}"
        print("HATA", name, e)
    out_rows.append(rec)

with open(OUT / "kaynaklar.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
    w.writeheader(); w.writerows(out_rows)
print("bitti:", sum(r["durum"] == "indirildi" for r in out_rows), "/", len(out_rows))
