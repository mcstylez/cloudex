"""Weapon (and souvenir) pictures: public-domain (CC0 / PDM) photos and drawings of real guns found through Openverse,
mostly museum photos on Wikimedia Commons. Downloads small thumbnails into <out>/<item>/ and records where
each came from in <out>/meta.json (same layout as fetch3.py, so process.py can cut them out and pixelate them).

  python3 tools/item_images/fetch_weapons.py <out dir> [item ...]"""
import json, sys, os, re, time, urllib.request, urllib.parse
OUT = sys.argv[1]
Q = {"shotgun": ["double barrel shotgun", "side by side shotgun", "shotgun"],
     "rifle": ["assault rifle", "m16 rifle", "carbine rifle", "ar-15 rifle"],
     "revolver": ["smith wesson revolver", "revolver pistol", "revolver"],
     "six_shooter": ["colt single action army", "colt peacemaker", "colt revolver 1873"],
     "golden_revolver": ["engraved revolver gold", "gold inlaid revolver", "presentation revolver"],
     # the quarantine camp's steel and molotov, and Ashby's souvenirs (any Openverse source, not only Wikimedia)
     "steel": ["steel ingots", "steel bars", "steel billet", "iron ingot"],
     "molotov": ["molotov cocktail", "petrol bomb", "bottle with rag"],
     "bowling_pin": ["bowling pin", "bowling pins white background", "skittle"],
     "jesus_statue": ["jesus statue", "statue of christ", "sacred heart statue"]}
ANY = {"bowling_pin", "jesus_statue", "steel", "molotov"}
meta = json.load(open(f"{OUT}/meta.json")) if os.path.exists(f"{OUT}/meta.json") else {}
UA = {"User-Agent": "game-asset-fetch/1.0 (personal game project)"}
def get(url, tries=3):
    for t in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and t < tries - 1: time.sleep(10 * (t + 1)); continue
            raise
def small(url):
    """a 330px thumbnail (one of the sizes Commons serves) of a Wikimedia Commons original"""
    m = re.match(r"https://upload\.wikimedia\.org/wikipedia/commons/(\w/\w\w)/([^/]+)$", url)
    if not m or url.lower().endswith((".svg", ".tif", ".tiff")): return url
    return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{m.group(1)}/{m.group(2)}/330px-{m.group(2)}"
for k in (sys.argv[2:] or list(Q)):
    os.makedirs(f"{OUT}/{k}", exist_ok=True); n = len(os.listdir(f"{OUT}/{k}"))
    for q in Q[k]:
        try: d = json.loads(get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license": "cc0,pdm", "page_size": 12, **({} if k in ANY else {"source": "wikimedia"})})))
        except Exception as e: print("ERR", k, q, e, flush=True); continue
        for r in d.get("results", []):
            if r["id"] in meta: continue
            try: data = get(small(r["url"]))
            except Exception as e:
                try: data = get(r["thumbnail"])
                except Exception as e2: print("skip", k, e2, flush=True); continue
            fn = f"{OUT}/{k}/{n:02d}.img"; open(fn, "wb").write(data); n += 1
            meta[r["id"]] = {"res": k, "file": fn, "title": r.get("title"), "creator": r.get("creator"), "license": r["license"], "license_version": r.get("license_version"), "source": r.get("source"), "landing": r.get("foreign_landing_url")}
            time.sleep(1.5)
        json.dump(meta, open(f"{OUT}/meta.json", "w"), indent=1)
    print("done", k, n, flush=True)
