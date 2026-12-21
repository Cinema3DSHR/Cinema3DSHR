"""Baja un HDRI de estudio de Poly Haven (CC0) a 1K. Uso: python3 hdri.py <salida.hdr>"""
import json, sys, urllib.request
UA = {"User-Agent": "estudio-fusil/1.0"}
for pid in ["studio_small_09", "studio_small_08", "studio_small_03"]:
    try:
        f = json.load(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/" + pid, headers=UA), timeout=60))
        open(sys.argv[1], "wb").write(urllib.request.urlopen(urllib.request.Request(f["hdri"]["1k"]["hdr"]["url"], headers=UA), timeout=120).read())
        print("HDRI", pid); break
    except Exception as e:
        print("no", pid, e)
else:
    raise SystemExit("sin HDRI")
