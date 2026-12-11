import json, sys, urllib.request, urllib.parse, os, time
OUT = sys.argv[1]
Q = {"cooked_meat": ["roast chicken leg isolated", "grilled steak isolated"], "stew": ["bowl of stew", "soup bowl isolated"],
     "potato": ["potato isolated white background", "potatoes isolated"], "pumpkin": ["orange pumpkin isolated white", "squash pumpkin isolated"],
     "timber": ["firewood isolated white background", "stack of firewood isolated"], "corn": ["corn cob isolated white background", "ear of corn isolated"],
     "raw_meat": ["raw steak isolated white background", "raw meat isolated"], "bread": ["bread loaf isolated white background"],
     "bed": ["bed isolated white background", "antique bed illustration"], "table": ["wooden table isolated white background"], "chair": ["wooden chair isolated white background"],
     "deer_head": ["deer head antlers illustration", "stag head trophy"], "radio": ["vintage radio isolated white background", "old radio isolated"], "lantern": ["oil lantern isolated white background", "kerosene lamp isolated"],
     "campfire": ["campfire illustration", "bonfire isolated"], "log_seat": ["tree log isolated white background", "wooden log isolated"], "fireplace": ["fireplace illustration", "stone fireplace isolated"],
     "rug": ["rug isolated white background", "carpet isolated"], "log_cabin": ["log cabin illustration", "log cabin isolated"], "farm_field": ["vegetable garden illustration", "plowed field illustration"],
     "cooking_station": ["wood burning stove isolated", "antique cast iron stove illustration"],
     # weapons: museum photos and old catalogue drawings of real guns
     "shotgun": ["double barrel shotgun", "shotgun isolated", "side by side shotgun"], "rifle": ["assault rifle isolated", "m16 rifle", "carbine rifle isolated"],
     "revolver": ["revolver isolated", "smith wesson revolver", "revolver pistol"], "six_shooter": ["colt single action army", "colt peacemaker revolver", "colt revolver 1873"],
     "golden_revolver": ["engraved revolver", "gold revolver", "presentation revolver"]}
meta = json.load(open(f"{OUT}/meta.json")) if os.path.exists(f"{OUT}/meta.json") else {}
def get(url):
    for t in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "game-asset-fetch/1.0"}), timeout=40).read()
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(30 * (t + 1)); continue
            raise
    raise Exception("429 x6")
for k in (sys.argv[2:] or list(Q)):
    os.makedirs(f"{OUT}/{k}", exist_ok=True); n = len(os.listdir(f"{OUT}/{k}"))
    for q in Q[k]:
        for src in ["wikimedia", None]:
            params = {"q": q, "license": "cc0,pdm", "page_size": 8}
            if src: params["source"] = src
            try: d = json.loads(get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(params)))
            except Exception as e: print("ERR", k, e, flush=True); continue
            for r in d.get("results", []):
                if r["id"] in meta: continue
                try:
                    try: data = get(r["thumbnail"])
                    except Exception: data = get(r["url"])   # the thumbnail proxy can fail; fetch the original
                    time.sleep(2)
                    fn = f"{OUT}/{k}/{n:02d}.img"; open(fn, "wb").write(data); n += 1
                    meta[r["id"]] = {"res": k, "file": fn, "title": r.get("title"), "creator": r.get("creator"), "license": r["license"], "license_version": r.get("license_version"), "source": r.get("source"), "landing": r.get("foreign_landing_url")}
                except Exception as e: print("skip", k, e, flush=True)
            json.dump(meta, open(f"{OUT}/meta.json", "w"), indent=1); time.sleep(8)
    print("done", k, n, flush=True)
